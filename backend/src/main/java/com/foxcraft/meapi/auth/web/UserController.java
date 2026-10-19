package com.foxcraft.meapi.auth.web;

import io.swagger.v3.oas.annotations.Operation;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.dto.request.CreateUserRequest;
import com.foxcraft.meapi.auth.dto.request.UserAccessRequest;
import com.foxcraft.meapi.auth.dto.request.UserUpdateRequest;
import com.foxcraft.meapi.auth.dto.response.BulkRegistrationResponse;
import com.foxcraft.meapi.auth.dto.response.ProvisioningStatusResponse;
import com.foxcraft.meapi.auth.dto.response.GenericResponse;
import com.foxcraft.meapi.auth.dto.response.UserAccessResponse;
import com.foxcraft.meapi.auth.dto.response.UserResponse;
import com.foxcraft.meapi.auth.service.UserService;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/** User management, limited to the caller's tenant and its sub-tenants. */
@RestController
@RequestMapping("users")
@RequiredArgsConstructor
public class UserController {

    private final UserService userService;

    @PostMapping(produces = { MediaType.APPLICATION_JSON_VALUE })
    @Operation(summary = "Create a user with roles, tenant and optional access overrides")
    @PreAuthorize("@access.has('users:manage')")
    public GenericResponse<UserResponse> createUser(@Valid @RequestBody CreateUserRequest createUserRequest) {
        return userService.createUser(createUserRequest);
    }

    @PostMapping(value = "/bulk", produces = { MediaType.APPLICATION_JSON_VALUE })
    @PreAuthorize("@access.has('users:manage')")
    public GenericResponse<BulkRegistrationResponse> createUsers(
            @Valid @RequestBody List<CreateUserRequest> createUserRequest) {
        return userService.createUsers(createUserRequest);
    }

    @PutMapping("/{id}")
    @PreAuthorize("@access.has('users:manage')")
    public UserResponse update(@PathVariable(name = "id") UUID userId, @RequestBody UserUpdateRequest updateRequest) {
        return userService.update(userId, updateRequest);
    }

    @GetMapping
    @PreAuthorize("@access.has('users:view')")
    public List<UserResponse> getUsers() {
        return userService.getUsersList();
    }

    @GetMapping("/pages")
    @PreAuthorize("@access.has('users:view')")
    public Page<UserResponse> fetchUsers(@RequestParam(required = false) String searchTerm,
            @RequestParam(required = false) UUID entityId,
            @RequestParam(required = false) String roleName,
            @RequestParam(required = false) Status status,
            Pageable pageable) {
        return userService.fetchUsers(searchTerm, entityId, roleName, status, pageable);
    }

    @GetMapping("/check-email")
    @PreAuthorize("@access.has('users:manage')")
    public ResponseEntity<Boolean> checkEmail(@RequestParam(value = "email") final String email) {
        return ResponseEntity.ok(userService.userExistsByEmail(email));
    }

    @Operation(summary = "Deactivate a user")
    @DeleteMapping("/{id}")
    @PreAuthorize("@access.has('users:manage')")
    public void deactivate(@PathVariable(name = "id") UUID userId) {
        userService.deactivateUser(userId);
    }

    @Operation(summary = "Activate a deactivated user")
    @PutMapping("/{id}/activate")
    @PreAuthorize("@access.has('users:manage')")
    public UserResponse activate(@PathVariable(name = "id") UUID userId) {
        return userService.activateUser(userId);
    }

    @PutMapping("/{id}/roles")
    @Operation(summary = "Replace the user's roles (role names or ids)")
    @PreAuthorize("@access.has('users:manage')")
    public UserResponse setRoles(@PathVariable(name = "id") UUID userId, @RequestBody List<String> roles) {
        return userService.setRoles(userId, roles);
    }

    @GetMapping("/{id}/access")
    @Operation(summary = "The user's role defaults, overrides and effective access")
    @PreAuthorize("@access.has('users:view')")
    public UserAccessResponse getAccess(@PathVariable(name = "id") UUID userId) {
        return userService.getAccess(userId);
    }

    @PutMapping("/{id}/access")
    @Operation(summary = "Replace the user's permission overrides, policy overrides and program/project assignments")
    @PreAuthorize("@access.has('users:manage')")
    public UserAccessResponse setAccess(@PathVariable(name = "id") UUID userId,
            @RequestBody UserAccessRequest request) {
        return userService.setAccess(userId, request);
    }

    @PutMapping("/{id}/entity/{entityId}")
    @Operation(summary = "Move the user to another tenant")
    @PreAuthorize("@access.has('users:manage')")
    public UserResponse moveToEntity(@PathVariable(name = "id") UUID userId, @PathVariable UUID entityId) {
        return userService.moveToEntity(userId, entityId);
    }

    @PostMapping("/{id}/resend-invitation")
    @Operation(summary = "Email the set-password invitation again (and retry any failed provisioning)")
    @PreAuthorize("@access.has('users:manage')")
    public GenericResponse<UserResponse> resendInvitation(@PathVariable(name = "id") UUID userId) {
        return userService.resendInvitation(userId);
    }

    @GetMapping("/provisioning-status")
    @Operation(summary = "Where each user's account set-up in Keycloak stands: PENDING (queued / retrying), DONE or FAILED")
    @PreAuthorize("@access.has('users:view')")
    public Map<UUID, ProvisioningStatusResponse> provisioningStatus(@RequestParam List<UUID> ids) {
        return userService.provisioningStatus(ids);
    }

    @PostMapping("/{id}/provisioning/retry")
    @Operation(summary = "Run the user's unfinished account set-up again now")
    @PreAuthorize("@access.has('users:manage')")
    public GenericResponse<Integer> retryProvisioning(@PathVariable(name = "id") UUID userId) {
        int retried = userService.retryProvisioning(userId);
        return GenericResponse.<Integer>builder().data(retried)
                .message(retried == 0 ? "Nothing to retry." : "Retrying " + retried + " step(s).").build();
    }

    @GetMapping("/{id}")
    @PreAuthorize("@access.has('users:view')")
    public UserResponse getUser(@PathVariable(name = "id") UUID userId) {
        return userService.getUser(userId);
    }

    @PostMapping(value = "/reset-password")
    @Operation(summary = "Email the user a link to choose a new password")
    @PreAuthorize("@access.has('users:manage')")
    public GenericResponse<String> resetPassword(@Valid @RequestBody UUID useId) {
        return userService.resetPassword(useId);
    }
}
