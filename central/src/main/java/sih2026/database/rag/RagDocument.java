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

import jakarta.persistence.*;
import lombok.Getter;
import lombok.Setter;
import sih2026.database.user.Department;

import java.time.LocalDateTime;

@Getter
@Setter
@Entity
@Table(name = "rag_document")
public class RagDocument {
    @Id
    @GeneratedValue(strategy = GenerationType.AUTO)
    private long id;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private Department department;

    @Column(nullable = false)
    private String documentName;

    @Column(nullable = false)
    private String documentId;

    @Column(nullable = false)
    private String mimeType;

    @Column(nullable = false)
    private LocalDateTime creationTime;

    RagDocument() {
    }

    public RagDocument(Department department, String documentName, String documentId, String mimeType) {
        this.department = department;
        this.documentName = documentName;
        this.documentId = documentId;
        this.mimeType = mimeType;
        this.creationTime = LocalDateTime.now();
    }
}
