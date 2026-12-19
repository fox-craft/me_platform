package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.response.MyProfileResponse;
import com.foxcraft.meapi.corev2.service.MyProfileService;
import io.swagger.v3.oas.annotations.Operation;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** The signed-in user's own profile: any signed-in user may read theirs. */
@RestController("v2MyProfileController")
@RequestMapping("/v2/me")
@RequiredArgsConstructor
public class MyProfileController {
    private final MyProfileService service;

    @GetMapping("/profile")
    @Operation(summary = "The caller's profile: names, organisation and unit, roles, permissions, and the programs and projects they reach")
    public MyProfileResponse profile() {
        return service.profile();
    }
}
