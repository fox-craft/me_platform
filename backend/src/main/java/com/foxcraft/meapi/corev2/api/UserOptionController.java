package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.response.MinimalUser;
import com.foxcraft.meapi.corev2.service.UserRefService;
import io.swagger.v3.oas.annotations.Operation;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/** The users a program/project manager or activity staff can be picked from, for callers who edit programs or projects. */
@RestController("v2UserOptionController")
@RequiredArgsConstructor
public class UserOptionController {
    private final UserRefService service;

    @GetMapping("/v2/users/options")
    @Operation(summary = "Active users of the caller's entities, as id and name")
    @PreAuthorize("@access.hasAny('projects:create', 'projects:edit', 'projects:edit:own', 'programs:create', 'programs:edit', 'forms:link')")
    public List<MinimalUser> options() {
        return service.options();
    }
}
