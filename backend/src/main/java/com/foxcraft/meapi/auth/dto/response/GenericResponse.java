package com.foxcraft.meapi.auth.dto.response;

import lombok.Builder;
import lombok.Data;

@Data
@Builder
public class GenericResponse<T> {
    String message;
    T data;
}
