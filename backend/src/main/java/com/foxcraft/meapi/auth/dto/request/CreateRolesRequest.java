package com.foxcraft.meapi.auth.dto.request;

import lombok.Data;

import java.util.List;

@Data
public class CreateRolesRequest {
    private final List<String> roleNames;
}
