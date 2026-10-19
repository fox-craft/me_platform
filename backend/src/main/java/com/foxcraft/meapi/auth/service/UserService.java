package com.foxcraft.meapi.auth.service;

import jakarta.persistence.criteria.Join;
import jakarta.persistence.criteria.Predicate;
import jakarta.validation.Valid;
import lombok.AllArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Slice;
import org.springframework.data.domain.SliceImpl;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.access.EffectiveAccess;
import com.foxcraft.meapi.auth.access.PermissionMatcher;
import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.DataScope;
import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.dto.request.CreateUserRequest;
import com.foxcraft.meapi.auth.dto.request.UserAccessRequest;
import com.foxcraft.meapi.auth.dto.request.UserUpdateRequest;
import com.foxcraft.meapi.auth.dto.response.BulkRegistrationResponse;
import com.foxcraft.meapi.auth.dto.response.GenericResponse;
import com.foxcraft.meapi.auth.dto.response.ProvisioningStatusResponse;
import com.foxcraft.meapi.auth.dto.response.UserAccessResponse;
import com.foxcraft.meapi.auth.dto.response.UserResponse;
import com.foxcraft.meapi.auth.exception.AppException;
import com.foxcraft.meapi.auth.exception.UserCreationException;
import com.foxcraft.meapi.auth.mapper.UserMapper;
import com.foxcraft.meapi.auth.repository.PermissionRepository;
import com.foxcraft.meapi.auth.repository.RoleRepository;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.auth.provisioning.PasswordResetRequestedEvent;
import com.foxcraft.meapi.auth.provisioning.ProvisioningService;
import com.foxcraft.meapi.auth.provisioning.UserAccountChangedEvent;
import com.foxcraft.meapi.auth.provisioning.UserInvitedEvent;
import com.foxcraft.meapi.messaging.AccountEmails;

import java.util.ArrayList;
import java.util.Collection;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Users and their access. Callers manage only users of their own tenant subtree, and
 * can only hand out roles/permissions they hold themselves (no privilege escalation).
 */
@Service
@Slf4j
@AllArgsConstructor
public class UserService {
    public static Locale DEFAULT_LOCALE = Locale.ENGLISH;
    private final UserRepository userRepository;

    private final RoleRepository roleRepository;
    private final PermissionRepository permissionRepository;
    private final UserMapper userMapper;
    private final EntityService entityService;
    private final AccessService access;
    private final AccountEmails accountEmails;
    private final ProvisioningService provisioning;
    private final ApplicationEventPublisher events;

    public User getUserById(final UUID id) {
        return userRepository.findById(id).orElseThrow(
                () -> new UsernameNotFoundException(String.format("User not found with id : %s", id)));
    }

    @Transactional(readOnly = true)
    public UserResponse getUser(UUID id) {
        User user = getUserById(id);
        requireVisible(user);
        return userMapper.toResponse(user);
    }

    /**
     * The signed-in user's profile with the access the API enforces for them (the principal's:
     * stored roles plus those the Keycloak token carries), for /auth/me.
     */
    @Transactional(readOnly = true)
    public UserResponse getProfile(UserPrincipal principal) {
        UserResponse user = userMapper.toResponse(getUserById(principal.getId()));
        return new UserResponse(user.id(), user.status(), user.email(), user.firstName(), user.lastName(),
                user.imageUrl(), user.authProviders(), principal.getRoleNames(), principal.getPermissions(),
                principal.getPolicy(), user.programIds(), user.projectIds(), user.dateActivated(),
                user.dateDeactivated(), user.lastLogin(), user.entity(), user.audit());
    }

    public User getUserByEmailOrUsername(final String email) {
        return userRepository.findUserByEmail(email)
                .orElseThrow(
                        () -> new UsernameNotFoundException(
                                String.format("User not found with username or email : %s", email)));
    }

    public boolean userExistsByEmail(final String email) {
        return userRepository.existsByEmail(email);
    }

    @Transactional
    public GenericResponse<UserResponse> createUser(final CreateUserRequest createUserRequest) {
        if (userRepository.existsByEmail(createUserRequest.email())) {
            throw new UserCreationException("error.email.used");
        }

        UUID entityId = createUserRequest.entityId() != null ? UUID.fromString(createUserRequest.entityId())
                : access.scope().entityId();
        if (entityId != null) {
            access.requireTenant(entityId);
        }
        Set<Role> roles = resolveRoles(createUserRequest.roleNames());
        Set<Permission> granted = resolvePermissions(createUserRequest.grantedPermissions());
        Set<Permission> revoked = resolvePermissions(createUserRequest.revokedPermissions());
        requireAssignable(roles, granted, createUserRequest.dataScope());

        // Saved locally first; UserInvitedEvent queues the Keycloak account and its set-password
        // email in this same transaction (auth/provisioning), retried until Keycloak acknowledges.
        User user = User.builder()
                .email(createUserRequest.email().trim().toLowerCase())
                .firstName(createUserRequest.firstName())
                .lastName(createUserRequest.lastName())
                .status(Status.PENDING_ACTIVATION)
                .roles(roles)
                .grantedPermissions(granted)
                .revokedPermissions(revoked)
                .dataScope(createUserRequest.dataScope())
                .publishedOnly(createUserRequest.publishedOnly())
                .donorKpisOnly(createUserRequest.donorKpisOnly())
                .aggregatesOnly(createUserRequest.aggregatesOnly())
                .programIds(copy(createUserRequest.programIds()))
                .projectIds(copy(createUserRequest.projectIds()))
                .entity(entityId == null ? null : entityService.getEntityById(entityId))
                .build();

        User saved;
        try {
            saved = userRepository.save(user);
        } catch (Exception e) {
            log.error(null, e);
            throw new AppException(e.getMessage());
        }
        events.publishEvent(new UserInvitedEvent(saved.getId()));
        return GenericResponse.<UserResponse>builder()
                .message("User created. Their sign-in account is being set up; they will get an email to set "
                        + "their password.")
                .data(userMapper.toResponse(saved))
                .build();
    }

    /**
     * Sends the set-password invitation again (e.g. the link expired), and retries any of the
     * user's provisioning that failed.
     */
    @Transactional
    public GenericResponse<UserResponse> resendInvitation(UUID userId) {
        User user = getUserById(userId);
        requireManageable(user);
        if (user.getStatus() != Status.ACTIVE && user.getStatus() != Status.PENDING_ACTIVATION) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Only invited or active users can be invited");
        }
        provisioning.retry(userId);
        events.publishEvent(new UserInvitedEvent(userId));
        return GenericResponse.<UserResponse>builder()
                .message("Invitation queued for " + user.getEmail() + ".")
                .data(userMapper.toResponse(user))
                .build();
    }

    /** Where each user's set-up in Keycloak stands (PENDING, DONE or FAILED), for the users list. */
    @Transactional(readOnly = true)
    public Map<UUID, ProvisioningStatusResponse> provisioningStatus(Collection<UUID> userIds) {
        List<UUID> visible = userRepository.findAllById(userIds).stream()
                .filter(u -> access.scope().tenantIds() == null
                        || (u.getEntity() != null && access.scope().tenantIds().contains(u.getEntity().getId())))
                .map(User::getId).toList();
        return provisioning.statusByUser(visible);
    }

    /** Runs the user's unfinished provisioning again now. */
    @Transactional
    public int retryProvisioning(UUID userId) {
        requireManageable(getUserById(userId));
        return provisioning.retry(userId);
    }

    @Transactional
    public UserResponse update(final UUID userId, final UserUpdateRequest updateRequest) {
        User user = getUserById(userId);
        requireManageable(user);
        updateRequest.getFirstName().ifPresent(user::setFirstName);
        updateRequest.getLastName().ifPresent(user::setLastName);
        user = userRepository.save(user);
        events.publishEvent(new UserAccountChangedEvent(userId));
        return userMapper.toResponse(user);
    }

    @Transactional(readOnly = true)
    public List<UserResponse> getUsersList() {
        return userRepository.findAll(visibleUsers()).stream()
                .map(userMapper::toResponse)
                .collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public Slice<UserResponse> getUsers(Pageable pageable) {
        Slice<User> userList = userRepository.findAll(visibleUsers(), pageable);

        List<UserResponse> dtoList = userList.getContent()
                .stream()
                .map(userMapper::toResponse)
                .collect(Collectors.toList());

        return new SliceImpl<>(dtoList, pageable, userList.hasNext());
    }

    @Transactional
    public void deactivateUser(UUID userId) {
        User user = getUserById(userId);
        requireManageable(user);
        user.deactivate();
        userRepository.save(user);
        events.publishEvent(new UserAccountChangedEvent(userId)); // disables the account, ends its sessions
    }

    /**
     * Activates a deactivated user, or approves an access request: that needs a tenant
     * and at least one role first, and emails the user that they can now sign in.
     */
    @Transactional
    public UserResponse activateUser(UUID userId) {
        User user = getUserById(userId);
        requireManageable(user);
        boolean accessRequest = user.getStatus() == Status.ACCESS_REQUEST;
        if (accessRequest && (user.getEntity() == null || user.getRoles() == null || user.getRoles().isEmpty())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Assign an entity and at least one role before approving this access request");
        }
        user.activate();
        user = userRepository.save(user);
        events.publishEvent(new UserAccountChangedEvent(userId));
        if (accessRequest) {
            accountEmails.accessGranted(user);
        }
        return userMapper.toResponse(user);
    }

    /** Replaces the user's roles; each reference is a role name or id. */
    @Transactional
    public UserResponse setRoles(UUID userId, Collection<String> roleRefs) {
        User user = getUserById(userId);
        requireManageable(user);
        Set<Role> roles = resolveRoles(roleRefs);
        requireAssignable(roles, Set.of(), null);
        user.setRoles(roles);
        events.publishEvent(new UserAccountChangedEvent(userId));
        return userMapper.toResponse(userRepository.save(user));
    }

    @Transactional(readOnly = true)
    public UserAccessResponse getAccess(UUID userId) {
        User user = getUserById(userId);
        requireVisible(user);
        return toAccessResponse(user);
    }

    /** Replaces the user's access overrides and program/project assignments (and roles, when given). */
    @Transactional
    public UserAccessResponse setAccess(UUID userId, UserAccessRequest request) {
        User user = getUserById(userId);
        requireManageable(user);
        Set<Role> roles = request.roleNames() == null ? user.getRoles() : resolveRoles(request.roleNames());
        Set<Permission> granted = resolvePermissions(request.grantedPermissions());
        Set<Permission> revoked = resolvePermissions(request.revokedPermissions());
        requireAssignable(request.roleNames() == null ? Set.of() : roles, granted, request.dataScope());

        // Removing a revocation or an override can restore access from retained roles.
        // Validate the proposed effective access before mutating the managed user.
        User proposed = User.builder().roles(roles).grantedPermissions(granted).revokedPermissions(revoked)
                .dataScope(request.dataScope()).publishedOnly(request.publishedOnly())
                .donorKpisOnly(request.donorKpisOnly()).aggregatesOnly(request.aggregatesOnly()).build();
        access.requireGrantableAccess(EffectiveAccess.permissions(proposed), EffectiveAccess.policy(proposed),
                "this access configuration");

        user.setRoles(roles);
        user.setGrantedPermissions(granted);
        user.setRevokedPermissions(revoked);
        user.setDataScope(request.dataScope());
        user.setPublishedOnly(request.publishedOnly());
        user.setDonorKpisOnly(request.donorKpisOnly());
        user.setAggregatesOnly(request.aggregatesOnly());
        user.setProgramIds(copy(request.programIds()));
        user.setProjectIds(copy(request.projectIds()));
        if (request.roleNames() != null) {
            events.publishEvent(new UserAccountChangedEvent(userId));
        }
        return toAccessResponse(userRepository.save(user));
    }

    /** Moves a user to another tenant; both must be within the caller's tenants. */
    @Transactional
    public UserResponse moveToEntity(UUID userId, UUID entityId) {
        User user = getUserById(userId);
        requireManageable(user);
        access.requireTenant(entityId);
        AppEntity entity = entityService.getEntityById(entityId);
        user.setEntity(entity);
        events.publishEvent(new UserAccountChangedEvent(userId)); // tenant_id in Keycloak
        return userMapper.toResponse(userRepository.save(user));
    }

    @Transactional(readOnly = true)
    public List<UserResponse> getUsersOfEntity(UUID entityId) {
        access.requireTenant(entityId);
        return userRepository.findAll((root, query, cb) -> cb.equal(root.get("entity").get("id"), entityId))
                .stream().map(userMapper::toResponse).toList();
    }

    @Transactional
    public GenericResponse<BulkRegistrationResponse> createUsers(@Valid List<CreateUserRequest> createUsersRequest) {
        List<String> customErrors = new ArrayList<>();
        createUsersRequest.forEach(request -> {
            try {
                this.createUser(request);
            } catch (Exception e) {
                customErrors.add(request.email() + ": " + e.getMessage());
            }
        });
        int success = createUsersRequest.size() - customErrors.size();
        return GenericResponse.<BulkRegistrationResponse>builder()
                .data(BulkRegistrationResponse.builder().success(success).errors(customErrors).build())
                .message(!customErrors.isEmpty() ? "Bulk registration failed." : "")
                .build();
    }

    public User save(User user) {
        return userRepository.save(user);
    }

    /** Emails the user a Keycloak link to choose a new password. */
    @Transactional
    public GenericResponse<String> resetPassword(@Valid UUID userId) {
        User user = this.getUserById(userId);
        requireManageable(user);
        events.publishEvent(new PasswordResetRequestedEvent(userId));
        return GenericResponse.<String>builder()
                .message("A link to choose a new password will be emailed to " + user.getEmail() + ".")
                .build();
    }

    /** Users matching the filters, within the caller's tenants. */
    @Transactional(readOnly = true)
    public Page<UserResponse> fetchUsers(String searchTerm, UUID entityId, String roleName, Status status,
            Pageable pageable) {
        Specification<User> filters = (root, query, cb) -> {
            List<Predicate> p = new ArrayList<>();
            if (searchTerm != null && !searchTerm.isBlank()) {
                String pattern = "%" + searchTerm.toLowerCase() + "%";
                p.add(cb.or(
                        cb.like(cb.lower(root.get("email")), pattern),
                        cb.like(cb.lower(root.get("firstName")), pattern),
                        cb.like(cb.lower(root.get("lastName")), pattern)));
            }
            if (entityId != null)
                p.add(cb.equal(root.get("entity").get("id"), entityId));
            if (status != null)
                p.add(cb.equal(root.get("status"), status));
            if (roleName != null && !roleName.isBlank()) {
                Join<User, Role> roles = root.join("roles");
                p.add(cb.equal(cb.upper(roles.get("name")), roleName.toUpperCase()));
                query.distinct(true);
            }
            return cb.and(p.toArray(new Predicate[0]));
        };
        return userRepository.findAll(filters.and(visibleUsers()), pageable).map(userMapper::toResponse);
    }

    public List<User> validateUserIds(List<UUID> assignees) {
        return userRepository.findAllById(assignees);

    }

    // ---------------------------------------------------------------- access guards

    private Specification<User> visibleUsers() {
        Set<UUID> tenants = access.scope().tenantIds();
        return (root, query, cb) -> tenants == null ? cb.conjunction()
                : tenants.isEmpty() ? cb.disjunction() : root.get("entity").get("id").in(tenants);
    }

    private void requireVisible(User user) {
        if (access.scope().tenantIds() != null) {
            access.requireTenant(user.getEntity() == null ? null : user.getEntity().getId());
        }
    }

    /** Within the caller's tenants, and not a super admin unless the caller is one. */
    private void requireManageable(User user) {
        requireVisible(user);
        boolean superUser = EffectiveAccess.permissions(user).contains(PermissionMatcher.ALL);
        if (superUser && !access.isSuperAdmin()) {
            throw new AccessDeniedException("Only a super admin can manage a super admin");
        }
    }

    /** No privilege escalation: the caller must hold what the roles, grants and scope override give. */
    private void requireAssignable(Collection<Role> roles, Collection<Permission> granted, DataScope scopeOverride) {
        for (Role role : roles) {
            access.requireGrantable(codes(role.getPermissions()), role.getDataScope(), "role " + role.getName());
        }
        access.requireGrantable(codes(granted), scopeOverride, "these permissions");
    }

    // ---------------------------------------------------------------- lookups

    /** Roles by name (case-insensitive) or id; unknown references are a 400. */
    private Set<Role> resolveRoles(Collection<String> refs) {
        Set<Role> roles = new HashSet<>();
        if (refs == null)
            return roles;
        for (String ref : refs) {
            Role role = parseUuid(ref) != null
                    ? roleRepository.findById(parseUuid(ref)).orElse(null)
                    : roleRepository.findRoleByName(ref.trim().toUpperCase()).orElse(null);
            if (role == null) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unknown role: " + ref);
            }
            roles.add(role);
        }
        return roles;
    }

    private Set<Permission> resolvePermissions(Collection<String> codes) {
        if (codes == null || codes.isEmpty())
            return new HashSet<>();
        List<Permission> found = permissionRepository.findByCodeIn(codes);
        Set<String> foundCodes = found.stream().map(Permission::getCode).collect(Collectors.toSet());
        List<String> unknown = codes.stream().filter(c -> !foundCodes.contains(c)).toList();
        if (!unknown.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unknown permissions: " + unknown);
        }
        return new HashSet<>(found);
    }

    private UserAccessResponse toAccessResponse(User user) {
        Map<String, Set<String>> rolePermissions = new LinkedHashMap<>();
        user.getRoles().stream().sorted((a, b) -> a.getName().compareTo(b.getName()))
                .forEach(role -> rolePermissions.put(role.getName(), codes(role.getPermissions())));
        return new UserAccessResponse(
                user.getId().toString(),
                userMapper.toMinimalResponse(user.getEntity()),
                new TreeSet<>(rolePermissions.keySet()),
                rolePermissions,
                codes(user.getGrantedPermissions()),
                codes(user.getRevokedPermissions()),
                user.getDataScope(),
                user.getPublishedOnly(),
                user.getDonorKpisOnly(),
                user.getAggregatesOnly(),
                copy(user.getProgramIds()),
                copy(user.getProjectIds()),
                EffectiveAccess.permissions(user),
                EffectiveAccess.policy(user));
    }

    private static Set<String> codes(Collection<Permission> permissions) {
        return permissions.stream().map(Permission::getCode).collect(Collectors.toCollection(TreeSet::new));
    }

    private static <T> Set<T> copy(Set<T> set) {
        return set == null ? new HashSet<>() : new HashSet<>(set);
    }

    private static UUID parseUuid(String value) {
        try {
            return UUID.fromString(value.trim());
        } catch (IllegalArgumentException e) {
            return null;
        }
    }
}
