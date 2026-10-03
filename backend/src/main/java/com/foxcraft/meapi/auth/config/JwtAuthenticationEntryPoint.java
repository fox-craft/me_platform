package com.foxcraft.meapi.auth.config;

import com.foxcraft.meapi.auth.sso.SignInRefusedException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.web.AuthenticationEntryPoint;
import org.springframework.stereotype.Component;

import java.io.IOException;

/**
 * Answers requests that couldn't be authenticated: 401 for a missing, invalid or expired
 * token; 403 {status, error: code, message} when the token is valid but the user may not use
 * the platform (SignInRefusedException), the body the frontend shows on its sign-in page.
 */
@Component
public class JwtAuthenticationEntryPoint implements AuthenticationEntryPoint {
    private static final Logger logger = LoggerFactory.getLogger(JwtAuthenticationEntryPoint.class);

    @Override
    public void commence(HttpServletRequest request, HttpServletResponse response, AuthenticationException e)
            throws IOException {
        response.setContentType("application/json");
        if (e instanceof SignInRefusedException refused) {
            logger.info("Sign-in refused ({}): {}", refused.getCode(), refused.getMessage());
            response.setStatus(HttpServletResponse.SC_FORBIDDEN);
            response.getWriter().write("{\"status\": 403, \"error\": \"" + json(refused.getCode())
                    + "\", \"message\": \"" + json(refused.getMessage()) + "\"}");
            return;
        }
        logger.debug("Responding with unauthorized error. Message - {}", e.getMessage());
        response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
        response.setHeader("WWW-Authenticate", "Bearer");
        response.getWriter().write("{\"status\": 401, \"error\": \"Unauthorized\", \"message\": \""
                + json(e.getMessage()) + "\"}");
    }

    private static String json(String value) {
        if (value == null)
            return "";
        StringBuilder out = new StringBuilder();
        for (char c : value.toCharArray()) {
            switch (c) {
                case '"' -> out.append("\\\"");
                case '\\' -> out.append("\\\\");
                case '\n' -> out.append("\\n");
                case '\r' -> out.append("\\r");
                case '\t' -> out.append("\\t");
                default -> out.append(c < 0x20 ? String.format("\\u%04x", (int) c) : String.valueOf(c));
            }
        }
        return out.toString();
    }
}
