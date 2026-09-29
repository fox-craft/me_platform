package com.foxcraft.meapi.messaging;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.mail.javamail.JavaMailSenderImpl;
import org.springframework.mail.javamail.MimeMessageHelper;
import org.springframework.mail.javamail.MimeMessagePreparator;
import org.springframework.stereotype.Service;

import com.foxcraft.meapi.config.AppConfig;

/**
 * Sends one email over SMTP, synchronously; failures are thrown. Only the outbox worker
 * (messaging/outbox/EmailOutboxWorker) calls it: application code queues emails through
 * AccountEmails / EmailOutboxService so they survive SMTP outages and are retried.
 */
@Service
@Slf4j
@RequiredArgsConstructor
public class MailService {
    private final JavaMailSender mailSender;
    private final AppConfig appConfig;

    /** Checks the SMTP settings at startup, so a broken mail setup shows in the logs before users need it. */
    @EventListener(ApplicationReadyEvent.class)
    public void checkConnection() {
        if (!(mailSender instanceof JavaMailSenderImpl impl)) {
            return;
        }
        try {
            impl.testConnection();
            log.info("SMTP connection to {}:{} OK", impl.getHost(), impl.getPort());
        } catch (Exception e) {
            log.warn("SMTP connection to {}:{} failed: {}. Emails stay queued in app_email_outbox and are retried; "
                    + "check SPRING_SMTP_* settings.", impl.getHost(), impl.getPort(), e.getMessage());
        }
    }

    public void send(String[] recipients, String subject, String html) {
        MimeMessagePreparator preparator = mimeMessage -> {
            MimeMessageHelper message = new MimeMessageHelper(mimeMessage, "UTF-8");
            message.setTo(recipients);
            message.setFrom(appConfig.getEmailConfig().getOrigin(), appConfig.getEmailConfig().getEntity());
            message.setSubject(subject);
            message.setText(html == null ? "" : html, true);
        };
        mailSender.send(preparator);
    }
}
