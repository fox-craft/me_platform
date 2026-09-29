package com.foxcraft.meapi.auth.dto.response;

import lombok.Builder;
import lombok.Data;

import java.util.List;

@Builder
@Data
public class BulkRegistrationResponse {
    final int success;
    final int failed;
    final List<String> errors;
}
