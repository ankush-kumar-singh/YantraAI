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

import org.springframework.security.core.session.SessionInformation;
import org.springframework.security.core.session.SessionRegistry;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.stereotype.Service;

@Service
public class UserSessionInvalidator {
    private final SessionRegistry sessionRegistry;

    public UserSessionInvalidator(SessionRegistry sessionRegistry) {
        this.sessionRegistry = sessionRegistry;
    }

    public void invalidateAllUserSessions(String username) {
        sessionRegistry
                .getAllPrincipals()

                .stream()

                .filter(principal -> {

                    if (principal instanceof UserDetails x) {
                        return x.getUsername().equals(username);
                    }

                    return principal.toString().equals(username);
                })

                .forEach(principal ->
                        sessionRegistry

                                .getAllSessions(principal, false)

                                .forEach(SessionInformation::expireNow)
                );
    }
}
