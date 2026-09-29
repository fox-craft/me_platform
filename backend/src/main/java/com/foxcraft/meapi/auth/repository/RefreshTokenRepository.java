package com.foxcraft.meapi.auth.repository;

import org.springframework.stereotype.Component;

import com.foxcraft.meapi.auth.domain.User;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@Component
public class RefreshTokenRepository {

    private final Map<String, User> tokens = new ConcurrentHashMap<>();

    public User findUserDetailsByToken(String token) {
        return tokens.get(token);
    }

    public void save(String token, User user) {
        tokens.put(token, user);
    }
}
