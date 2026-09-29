package com.foxcraft.meapi.auth.dto.request;

import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.util.Optional;

@Getter
@NoArgsConstructor
@Setter
public class UserUpdateRequest {
    private String firstName;
    private String lastName;


    public Optional<String> getFirstName() {
        return Optional.ofNullable(firstName);
    }
    public Optional<String> getLastName() {
        return Optional.ofNullable(lastName);
    }
}
