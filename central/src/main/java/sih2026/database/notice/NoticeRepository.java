package sih2026.database.notice;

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
import org.springframework.data.jpa.repository.Query;
import sih2026.database.user.Department;

import java.util.List;
import java.util.Optional;

public interface NoticeRepository extends JpaRepository<Notice, Long> {

    List<Notice> findAllByUsernameAndDepartment(String username, Department department);

    List<Notice> findAllByUsernameAndDepartmentAndSeen(String username, Department department, boolean seen);

    Optional<Notice> findByUsernameAndDepartmentAndNoticeId(String username, Department department, String noticeId);

    @Query(value = """
            SELECT DISTINCT ON
                            (notice.notice_id) notice.notice_id AS noticeId,
                            notice.time AS issueTime,
                            notice.description AS description,
                            notice.message AS message
            FROM notice
            WHERE notice.department = :department
            ORDER BY notice.notice_id, notice.time DESC""",
            nativeQuery = true)
    List<NoticeDetailProjection> findAllUniqueDepartmentAndNoticeIdPair(String department);

    long deleteAllByDepartmentAndNoticeId(Department department, String noticeId);

    void deleteAllByUsername(String username);
}