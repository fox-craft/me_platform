package com.foxcraft.meapi.lib;

import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.AuditorAware;
import org.springframework.stereotype.Component;

import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.service.CurrentUserService;

import java.util.Optional;

@Component("auditorProvider")
@RequiredArgsConstructor
public class AuditorAwareImpl implements AuditorAware<String> {
    private final CurrentUserService currentUserService;

    @Override
    public Optional<String> getCurrentAuditor() {
        return Optional.ofNullable(currentUserService.getUserPrincipal())
                .map(UserPrincipal::getUsername)
                .or(() -> Optional.of("system"));
    }
}
