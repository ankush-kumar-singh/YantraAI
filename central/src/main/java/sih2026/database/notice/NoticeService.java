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

import jakarta.transaction.Transactional;
import org.springframework.stereotype.Service;
import sih2026.database.user.Department;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Service
public class NoticeService {
    private final NoticeRepository noticeRepository;

    public NoticeService(NoticeRepository noticeRepository) {
        this.noticeRepository = noticeRepository;
    }

    public List<NoticeInfo> getAllNotices(String username, Department department) {
        return noticeRepository.findAllByUsernameAndDepartment(username, department)
                .stream().map(notice -> new NoticeInfo(
                                notice.getNoticeId(),
                                notice.getDescription(),
                                "",
                                notice.isSeen(),
                                notice.getTime().toString()
                        )
                )
                .toList();
    }

    public List<NoticeInfo> getUnseenNotices(String username, Department department) {
        return noticeRepository.findAllByUsernameAndDepartmentAndSeen(username, department, false)
                .stream().map(notice -> new NoticeInfo(
                                notice.getNoticeId(),
                                notice.getDescription(),
                                "",
                                notice.isSeen(),
                                notice.getTime().toString()
                        )
                )
                .toList();
    }

    public NoticeInfo getNotice(String username, Department department, String noticeId) {
        Optional<Notice> optionalNotice = noticeRepository.findByUsernameAndDepartmentAndNoticeId(username, department, noticeId);
        if (optionalNotice.isEmpty()) {
            return null;
        }
        Notice notice = optionalNotice.get();

        if (!notice.isSeen()) {
            notice.setSeen(true);

            noticeRepository.save(notice);
        }

        return new NoticeInfo(
                notice.getNoticeId(),
                notice.getDescription(),
                notice.getMessage(),
                notice.isSeen(),
                notice.getTime().toString()
        );
    }

    public List<NoticeDetailProjection> getAllNoticesForDepartment(Department department) {
        return noticeRepository.findAllUniqueDepartmentAndNoticeIdPair(department.toString());
    }

    public void issueNotice(String username, Department department, String noticeId, String description, String message, LocalDateTime issueTime) {
        Notice notice = new Notice(
                username,
                department,
                noticeId,
                description,
                message,
                issueTime
        );

        noticeRepository.save(notice);
    }

    @Transactional
    public boolean deleteNoticeForDepartment(Department department, String noticeId) {
        return noticeRepository.deleteAllByDepartmentAndNoticeId(department, noticeId) > 0;
    }

    public record NoticeInfo(String notice_id, String description, String message, boolean seen, String time) {
    }
}
