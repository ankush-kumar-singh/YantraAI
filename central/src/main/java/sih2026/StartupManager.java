package sih2026;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import org.springframework.stereotype.Service;
import sih2026.database.chat.ChatService;
import sih2026.database.chat.ChatStorageHandler;
import sih2026.database.document.DocumentService;
import sih2026.database.document.DocumentStorageManager;
import sih2026.database.user.Department;
import sih2026.database.user.UserData;
import sih2026.database.user.UserService;

import java.nio.file.Files;
import java.nio.file.Path;

@Service
public class StartupManager {
    private final UserService userService;
    private final DocumentService documentService;
    private final ChatService chatService;

    public StartupManager(UserService userService, DocumentService documentService, ChatService chatService) {
        this.userService = userService;
        this.documentService = documentService;
        this.chatService = chatService;
        performStartUpTask();
    }

    public void performStartUpTask() {
        IO.println("Cleaning up storage....");
        registerDefaultUsers();
        cleanUpUnregisteredChats();
        cleanUpUnregisteredDocuments();
        IO.println("Unused data cleaned.");
    }

    public void registerDefaultUsers() {
        try {
            UserData request = new UserData(
                    "a1",
                    "123",
                    Department.ADMIN,
                    "Anonymous",
                    "01/01/2026",
                    "+911234567890",
                    "xyz@gmail.com",
                    "Admin");

            try {
                userService.addUser(request);
            } catch (Exception _) {
            }

            request = new UserData(
                    "a2",
                    "123",
                    Department.IT,
                    "Anonymous",
                    "01/01/2026",
                    "+911234567890",
                    "xyz@gmail.com",
                    "Nework Manager");

            try {
                userService.addUser(request);
            } catch (Exception _) {
            }

            request = new UserData(
                    "a3",
                    "123",
                    Department.QUALITY_CONTROL,
                    "Anonymous",
                    "01/01/2026",
                    "+911234567890",
                    "xyz@gmail.com",
                    "QA");

            try {
                userService.addUser(request);
            } catch (Exception _) {
            }
        } catch (Exception _) {
        }
    }

    public void cleanUpUnregisteredChats() {
        try {
            String chatStoragePath = ChatStorageHandler.CHAT_STORAGE_PATH;
            performRecursiveChatCleaning(Path.of(chatStoragePath));
        } catch (Exception _) {
        }
    }

    private void performRecursiveChatCleaning(Path path) {
        try {
            if (Files.isDirectory(path)) {
                Files.list(path).forEach(this::performRecursiveChatCleaning);
                Files.delete(path);
            } else {
                String chatId = path.getFileName().toString();

                if (chatId.contains(".")) {
                    chatId = chatId.substring(0, chatId.indexOf("."));
                }

                if (!chatService.anyChatExistsById(chatId)) {
                    Files.delete(path);
                }
            }
        } catch (Exception e) {
        }
    }

    public void cleanUpUnregisteredDocuments() {
        try {
            String documentStoragePath = DocumentStorageManager.DOCUMENT_STORAGE_PATH;
            performRecursiveDocumentCleaning(Path.of(documentStoragePath));
        } catch (Exception _) {
        }
    }

    private void performRecursiveDocumentCleaning(Path path) {
        try {
            if (Files.isDirectory(path)) {
                Files.list(path).forEach(this::performRecursiveChatCleaning);
                Files.delete(path);
            } else {
                String documentId = path.getFileName().toString();

                if (!documentService.anyDocumentExistsById(documentId)) {
                    Files.delete(path);
                }
            }
        } catch (Exception e) {
        }
    }
}
