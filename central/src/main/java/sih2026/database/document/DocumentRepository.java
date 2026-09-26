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

import org.springframework.data.jpa.repository.JpaRepository;
import sih2026.database.user.Department;

import java.util.Optional;

public interface DocumentRepository extends JpaRepository<Document, Long> {
    boolean existsByDocumentId(String documentId);

    Optional<Document> findByUsernameAndDepartmentAndDocumentId(String username, Department department, String documentId);

    Optional<Document> findByDocumentId(String documentId);

    boolean existsByUsernameAndDepartmentAndDocumentId(String username, Department department, String documentId);

    void deleteAllByUsername(String username);
}
