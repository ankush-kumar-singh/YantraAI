package sih2026.database.chat;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import jakarta.transaction.Transactional;
import org.springframework.stereotype.Service;
import sih2026.database.user.Department;

import java.util.List;

@Service
public class ChatService {
    private final ChatRepository chatRepository;

    public ChatService(ChatRepository chatRepository) {
        this.chatRepository = chatRepository;
    }

    public boolean anyChatExistsById(String chatId) {
        return chatRepository.existsByChatId(chatId);
    }

    public List<Chat> getAllChats(String username) {
        return chatRepository.findAllByUsername(username);
    }

    public String createNewChat(String username, Department department, String description) {
        Chat chat = new Chat(username, department, description);
        chatRepository.save(chat);
        return chat.getChatId();
    }

    public boolean chatExists(String username, Department department, String chatId) {
        return chatRepository.existsByUsernameAndDepartmentAndChatId(username, department, chatId);
    }

    @Transactional
    public void deleteChat(String username, Department department, String chatId) {
        chatRepository.deleteByUsernameAndDepartmentAndChatId(username, department, chatId);
    }

    @Transactional
    public void deleteAllChatsForUsername(String username) {
        chatRepository.deleteAllByUsername(username);
    }
}
