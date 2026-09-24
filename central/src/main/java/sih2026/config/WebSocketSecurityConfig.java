package sih2026.config;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.messaging.Message;
import org.springframework.security.authorization.AuthorizationManager;
import org.springframework.security.config.annotation.web.socket.EnableWebSocketSecurity;
import org.springframework.security.messaging.access.intercept.MessageMatcherDelegatingAuthorizationManager;
import sih2026.database.user.Department;

@Configuration
@EnableWebSocketSecurity
public class WebSocketSecurityConfig {

    @Bean
    public AuthorizationManager<Message<?>> messageAuthorizationManager(
            MessageMatcherDelegatingAuthorizationManager.Builder messages
    ) {

        addSimpleNoticeSubscribeDestMatchers(
                messages
                        // Every normal WebSocket message must be authenticated
                        .nullDestMatcher().authenticated()

                        .simpDestMatchers("/app/admin/**").hasRole(Department.ADMIN.toString())

                        .simpDestMatchers("/app/user/**").authenticated()

                        .simpSubscribeDestMatchers("/user/**").authenticated()
        ).anyMessage().denyAll();

        return messages.build();
    }

    private MessageMatcherDelegatingAuthorizationManager.Builder addSimpleNoticeSubscribeDestMatchers(
            MessageMatcherDelegatingAuthorizationManager.Builder builder
    ) {

        for (Department department : Department.values()) {

            builder = builder
                    .simpSubscribeDestMatchers("/topic/notice/" + department.toString())
                    .hasRole(department.toString());

        }

        return builder;

        /*
        .simpSubscribeDestMatchers("/topic/notice/" + Department.ADMIN)
                .hasRole(Department.ADMIN.toString())

                .simpSubscribeDestMatchers("/topic/notice/" + Department.IT)
                .hasRole(Department.IT.toString())

                .simpSubscribeDestMatchers("/topic/notice/" + Department.QUALITY_CONTROL)
                .hasRole(Department.QUALITY_CONTROL.toString())
         */
    }
}