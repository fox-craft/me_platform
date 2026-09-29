package com.foxcraft.meapi.auth.service;

import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.stereotype.Service;

import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.repository.UserRepository;

@Service
public class CustomUserDetailServiceImpl implements UserDetailsService {
    private final UserRepository userRepository;

    public CustomUserDetailServiceImpl(UserRepository userRepository) {
        this.userRepository = userRepository;
    }

    @Override
    public UserDetails loadUserByUsername(String username) throws UsernameNotFoundException {
        var user = userRepository.findUserByEmail(username)
                .orElseThrow(() -> new UsernameNotFoundException("User not found with username or email :" + username));
        return UserPrincipal.create(user);
    }
}
