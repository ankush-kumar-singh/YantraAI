package sih2026.agent;

import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;
import sih2026.agent.tools.documentparser.DocumentParserTool;
import sih2026.agent.tools.rag.RagTool;
import sih2026.database.rag.RagDocumentStorageService;
import sih2026.database.user.Department;

import java.util.List;

@Service
public class RagManager {
    private final RagDocumentStorageService ragDocumentStorageService;
    private final DocumentParserTool documentParserTool;
    private final RagTool ragTool;

    public RagManager(RagDocumentStorageService ragDocumentStorageService, DocumentParserTool documentParserTool, RagTool ragTool) {
        this.ragDocumentStorageService = ragDocumentStorageService;
        this.documentParserTool = documentParserTool;
        this.ragTool = ragTool;
    }

    public boolean storeDocument(Department department, MultipartFile multipartFile) {
        try {
            RagDocumentStorageService.DocumentNameIdPathMimeType nameIdPathMimeType
                    = ragDocumentStorageService.storeDocument(department, multipartFile);

            try {
                String content = documentParserTool.readFile(nameIdPathMimeType.documentPath(), nameIdPathMimeType.mimeType());

                if (
                        ragTool.uploadDocument(
                                department,
                                nameIdPathMimeType.documentId(),
                                content
                        )
                ) {
                    return true;
                }

                throw new RuntimeException();
            } catch (Exception e) {
                e.printStackTrace();
                ragDocumentStorageService.deleteDocument(department, nameIdPathMimeType.documentId());
                return false;
            }
        } catch (Exception e) {
            e.printStackTrace();
            return false;
        }
    }

    public RagDocumentStorageService.DocumentNameIdPathMimeType getDocumentData(Department department, String documentId) {
        return ragDocumentStorageService.getDocumentWithId(department, documentId);
    }

    public List<RagDocumentStorageService.DocumentNameIdCreationTime> getStoredDocumentsList(Department department) {
        return ragDocumentStorageService.getAllDocumentNameIdCreationTimeForUserRole(department);
    }

    public boolean deleteDocument(Department department, String documentId) {
        if (!ragDocumentStorageService.deleteDocument(department, documentId)) {
            return false;
        }

        return ragTool.deleteDocument(department, documentId);
    }
}
