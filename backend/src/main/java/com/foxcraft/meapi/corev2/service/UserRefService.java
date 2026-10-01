package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.corev2.dto.response.MinimalUser;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Collection;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * Platform users as the framework refers to them (project manager, activity staff): the users a
 * caller may pick, and the picked ids resolved to users.
 */
@Service("v2UserRefService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class UserRefService {
    private final UserRepository userRepository;
    private final AccessService access;

    /** Active users of the caller's tenant subtree, by name. */
    public List<MinimalUser> options() {
        AccessScope scope = access.scope();
        return userRepository.findActiveRefs().stream()
                .filter(r -> scope.canSeeTenant((UUID) r[4]))
                .map(r -> new MinimalUser((UUID) r[0], name((String) r[1], (String) r[2], (String) r[3])))
                .sorted(Comparator.comparing(MinimalUser::name, String.CASE_INSENSITIVE_ORDER))
                .toList();
    }

    /** The user to assign; `current` (already assigned) is kept without a new check. */
    public User resolve(UUID id, User current) {
        if (id == null)
            return null;
        if (current != null && id.equals(current.getId()))
            return current;
        return pickable(id);
    }

    /** The users to assign; those in `current` are kept without a new check. */
    public Set<User> resolveAll(Collection<UUID> ids, Collection<User> current) {
        Set<User> users = new HashSet<>();
        for (UUID id : new HashSet<>(ids)) {
            users.add(current.stream().filter(u -> u.getId().equals(id)).findFirst().orElseGet(() -> pickable(id)));
        }
        return users;
    }

    private User pickable(UUID id) {
        User user = userRepository.findById(id).orElseThrow(() -> CoreV2Errors.badRequest("Unknown user: " + id));
        if (!access.scope().canSeeTenant(user.getEntity() == null ? null : user.getEntity().getId())) {
            throw CoreV2Errors.badRequest("Unknown user: " + id);
        }
        return user;
    }

    /** "First Last", or the email when the user has no name. */
    public static String name(String firstName, String lastName, String email) {
        String name = ((firstName == null ? "" : firstName) + " " + (lastName == null ? "" : lastName)).trim();
        return name.isEmpty() ? email : name;
    }
}
