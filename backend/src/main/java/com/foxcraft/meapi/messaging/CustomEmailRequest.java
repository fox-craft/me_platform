package com.foxcraft.meapi.messaging;

import lombok.Builder;
import lombok.Data;

@Builder
@Data
public class CustomEmailRequest {
    private String fromEntity;
    private String from;
    private String subject;
    private String body;
    private String[] recipients;
    private String[] ccRecipients;
    private String[] bcRecipients;
    private boolean html;
}
