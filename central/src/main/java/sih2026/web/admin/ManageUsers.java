package sih2026.web.admin;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import sih2026.config.UserSessionInvalidator;
import sih2026.database.chat.ChatService;
import sih2026.database.document.DocumentService;
import sih2026.database.notice.NoticeService;
import sih2026.database.user.UserData;
import sih2026.database.user.UserService;

@RestController
public class ManageUsers {

    private final UserService userService;
    private final UserSessionInvalidator sessionInvalidator;
    private final ChatService chatService;
    private final DocumentService documentService;
    private final NoticeService noticeService;

    public ManageUsers(UserService userService, UserSessionInvalidator sessionInvalidator, ChatService chatService, DocumentService documentService, NoticeService noticeService) {
        this.userService = userService;
        this.sessionInvalidator = sessionInvalidator;
        this.chatService = chatService;
        this.documentService = documentService;
        this.noticeService = noticeService;
    }

    @PostMapping("/admin/register")
    public ResponseEntity<String> registerUser(@RequestBody UserData userData) {
        try {
            userService.addUser(userData);
            return ResponseEntity.ok("User registered.");
        } catch (Exception e) {
            return ResponseEntity.badRequest().body(e.getMessage());
        }
    }

    @DeleteMapping("/admin/deregister/{username}")
    public ResponseEntity<String> deregister(@PathVariable("username") String username) {
        if (removeAllUserData(username)) {
            return ResponseEntity.ok("User removed.");
        }
        return ResponseEntity.badRequest().build();
    }

    private boolean removeAllUserData(String username) {
        if (!userService.removeUserByUsername(username)) {
            return false;
        }

        sessionInvalidator.invalidateAllUserSessions(username);

        chatService.deleteAllChatsForUsername(username);

        noticeService.deleteAllNoticesForUsername(username);

        documentService.deleteAllDocumentsForUsername(username);

        return true;
    }
}