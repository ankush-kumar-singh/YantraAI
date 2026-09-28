package sih2026.websocket.chat;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.web.bind.annotation.RestController;
import sih2026.agent.Agent;
import sih2026.database.user.Department;

@RestController
public class StopQuery {
    private final Agent agent;

    public StopQuery(Agent agent) {
        this.agent = agent;
    }

    @MessageMapping({"/user/stopresponse", "/admin/stopresponse"})
    public void stopQuery(StopQueryFormat stopQueryFormat, Authentication authentication) {
        String role = authentication.getAuthorities()
                .stream()
                .map(GrantedAuthority::getAuthority)
                .map(r -> r != null && r.startsWith("ROLE_") ? r.substring(5) : r)
                .findFirst()
                .orElse(null);

        String username = authentication.getName();

        Department department = Department.valueOf(role);

        agent.stopProcess(
                username,
                department,
                stopQueryFormat.chat_id(),
                stopQueryFormat.message_id()
        );
    }

    public record StopQueryFormat(String chat_id, String message_id) {
    }
}
