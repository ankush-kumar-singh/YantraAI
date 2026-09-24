package sih2026.database.rag;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import org.apache.tika.Tika;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;
import sih2026.database.user.Department;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.UUID;

@Service
public class RagDocumentStorageService {
    private static final String STORAGE_PATH = "rag/";
    private final Tika tika = new Tika();
    private final RagDocumentService ragDocumentService;

    public RagDocumentStorageService(RagDocumentService ragDocumentService) {
        this.ragDocumentService = ragDocumentService;
    }

    private String sanitizeFileName(String fileName) {
        if (fileName == null) {
            return "no_name";
        }

        return Path.of(fileName).normalize().getFileName().toString();
    }

    private Path getDocumentStoragePath(Department department, String documentId) {
        return Path.of(STORAGE_PATH, department.toString(), sanitizeFileName(documentId));
    }

    public DocumentNameIdPathMimeType storeDocument(Department department, MultipartFile multipartFile) {
        try {
            String documentId = UUID.randomUUID().toString();

            Path filePath = getDocumentStoragePath(department, documentId);

            Files.createDirectories(filePath.getParent());

            String fileName = sanitizeFileName(multipartFile.getOriginalFilename());

            multipartFile.transferTo(filePath);

            String mimeType = tika.detect(filePath);

            ragDocumentService.addDocument(department, fileName, documentId, mimeType);

            return new DocumentNameIdPathMimeType(fileName, documentId, filePath, mimeType);
        } catch (Exception e) {
            e.printStackTrace();
            return null;
        }
    }

    public List<DocumentNameIdMimeType> getAllDocumentNameAndIdsForUserRole(Department department) {
        List<RagDocument> ragDocuments = ragDocumentService.getAllDocumentsForUserRole(department);

        return ragDocuments
                .stream()
                .map(
                        ragDocument ->
                                new DocumentNameIdMimeType(
                                        ragDocument.getDocumentName(),
                                        ragDocument.getDocumentId(),
                                        ragDocument.getMimeType()
                                )
                )
                .toList();
    }

    public List<DocumentNameIdCreationTime> getAllDocumentNameIdCreationTimeForUserRole(Department department) {
        return ragDocumentService.getAllDocumentsForUserRole(
                        department
                )
                .stream()
                .map(ragDocument ->
                        new DocumentNameIdCreationTime(
                                ragDocument.getDocumentName(),
                                ragDocument.getDocumentId(),
                                ragDocument.getCreationTime().toString()
                        )
                )
                .toList();
    }

    public DocumentNameIdPathMimeType getDocumentWithId(Department department, String documentId) {
        RagDocument ragDocument = ragDocumentService.getDocument(department, documentId);

        if (ragDocument == null) {
            return null;
        }

        return new DocumentNameIdPathMimeType(
                ragDocument.getDocumentName(),
                ragDocument.getDocumentId(),
                getDocumentStoragePath(department, documentId),
                ragDocument.getMimeType()
        );
    }

    public boolean deleteDocument(Department department, String documentId) {
        try {
            ragDocumentService.removeDocument(department, documentId);

            Path filePath = getDocumentStoragePath(department, sanitizeFileName(documentId));

            Files.delete(filePath);
            return true;
        } catch (Exception _) {
            return false;
        }
    }

    public record DocumentNameIdPathMimeType(String documentName, String documentId, Path documentPath,
                                             String mimeType) {
    }

    public record DocumentNameIdMimeType(String document_name, String document_id, String mime_type) {
    }

    public record DocumentNameIdCreationTime(String document_name, String document_id, String creation_time) {
    }
}
