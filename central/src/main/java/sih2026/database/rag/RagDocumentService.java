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

import jakarta.transaction.Transactional;
import org.springframework.stereotype.Service;
import sih2026.database.user.Department;

import java.util.List;

@Service
public class RagDocumentService {
    private final RagDocumentRepository ragDocumentRepository;

    public RagDocumentService(RagDocumentRepository ragDocumentRepository) {
        this.ragDocumentRepository = ragDocumentRepository;
    }

    public boolean anyDocumentExistsById(String documentId) {
        return ragDocumentRepository.existsByDocumentId(documentId);
    }

    public void addDocument(Department department, String documentName, String documentId, String mimeType) {
        RagDocument ragDocument = new RagDocument(department, documentName, documentId, mimeType);
        ragDocumentRepository.save(ragDocument);
    }

    @Transactional
    public void removeDocument(Department department, String documentId) {
        ragDocumentRepository.deleteByDepartmentAndDocumentId(department, documentId);
    }

    public RagDocument getDocument(Department department, String documentId) {
        return ragDocumentRepository.findByDepartmentAndDocumentId(department, documentId).orElse(null);
    }

    public List<RagDocument> getAllDocumentsForUserRole(Department department) {
        return ragDocumentRepository.findAllByDepartment(department);
    }
}
