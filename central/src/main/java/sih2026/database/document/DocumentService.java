package sih2026.database.document;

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

import java.util.Optional;

@Service
public class DocumentService {
    private final DocumentRepository documentRepository;

    public DocumentService(DocumentRepository documentRepository) {
        this.documentRepository = documentRepository;
    }

    public boolean anyDocumentExistsById(String documentId) {
        return documentRepository.existsByDocumentId(documentId);
    }

    public void addDocumentData(String username, Department department, String documentName, String documentId, String mimeType) {
        Document document = new Document(username, department, documentName, documentId, mimeType);
        documentRepository.save(document);
    }

    public Document getDocumentData(String username, Department department, String documentId) {
        Optional<Document> document = documentRepository.findByUsernameAndDepartmentAndDocumentId(username, department, documentId);
        return document.orElse(null);
    }

    public Document getDocumentDataByDocumentId(String documentId) {
        Optional<Document> document = documentRepository.findByDocumentId(documentId);
        return document.orElse(null);
    }

    public String getDocumentMimeType(String username, Department department, String documentId) {
        Document document = getDocumentData(username, department, documentId);
        if (document == null) {
            return null;
        }
        return document.getMimeType();
    }

    public boolean documentExists(String username, Department department, String documentId) {
        return documentRepository.existsByUsernameAndDepartmentAndDocumentId(username, department, documentId);
    }

    @Transactional
    public void deleteAllDocumentsForUsername(String username) {
        documentRepository.deleteAllByUsername(username);
    }
}
