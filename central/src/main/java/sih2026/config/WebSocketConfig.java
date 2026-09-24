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

import org.springframework.context.annotation.Configuration;
import org.springframework.messaging.simp.config.MessageBrokerRegistry;
import org.springframework.web.socket.config.annotation.EnableWebSocketMessageBroker;
import org.springframework.web.socket.config.annotation.StompEndpointRegistry;
import org.springframework.web.socket.config.annotation.WebSocketMessageBrokerConfigurer;
import sih2026.database.user.Department;

import java.util.LinkedList;
import java.util.List;

@Configuration
@EnableWebSocketMessageBroker
public class WebSocketConfig implements WebSocketMessageBrokerConfigurer {

    @Override
    public void registerStompEndpoints(StompEndpointRegistry registry) {
        registry.addEndpoint("/ws")
                .setAllowedOriginPatterns("*");
    }

    @Override
    public void configureMessageBroker(MessageBrokerRegistry registry) {
        registry.enableSimpleBroker(getSimpleBrokers());

        registry.setApplicationDestinationPrefixes("/app");

        registry.setUserDestinationPrefix("/user");
    }

    private String[] getSimpleBrokers() {
        /*
                "/event",
                "/topic/notice/" + Department.ADMIN,
                "/topic/notice/" + Department.IT,
                "/topic/notice/" + Department.QUALITY_CONTROL
         */
        List<String> brokers = new LinkedList<>();

        brokers.add("/event");

        for (Department department : Department.values()) {
            brokers.add("/topic/notice/" + department.toString());
        }

        return brokers.toArray(String[]::new);
    }
}