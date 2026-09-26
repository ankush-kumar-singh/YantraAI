package sih2026.web.admin;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import sih2026.database.notice.NoticeDetailProjection;
import sih2026.database.notice.NoticeService;
import sih2026.database.user.Department;
import sih2026.database.user.UserService;
import sih2026.websocket.event.UserEventSender;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

@RestController
public class NoticeManager {
    private final UserService userService;
    private final NoticeService noticeService;
    private final UserEventSender userEventSender;
    private final ObjectMapper jsonParser = new ObjectMapper();

    public NoticeManager(UserService userService, NoticeService noticeService, UserEventSender userEventSender) {
        this.userService = userService;
        this.noticeService = noticeService;
        this.userEventSender = userEventSender;
    }

    @PostMapping("/admin/issuenotice/{department}")
    public ResponseEntity<String> issueNotice(@PathVariable("department") String department, @RequestBody NoticeData noticeData) {
        try {
            String noticeId = UUID.randomUUID().toString();
            if (department.equals("all")) {
                for (Department userRole : Department.values()) {
                    issueNoticeToDepartment(userRole, noticeId, noticeData);
                }
            } else {
                Department userRole = Department.valueOf(department);
                issueNoticeToDepartment(userRole, noticeId, noticeData);
            }
        } catch (IllegalArgumentException _) {
            return ResponseEntity.badRequest().body("Department doesn't exist.");
        } catch (Exception e) {
            return ResponseEntity.internalServerError().body(e.getMessage());
        }
        return ResponseEntity.ok("Sent");
    }

    private void issueNoticeToDepartment(Department department, String noticeId, NoticeData noticeData) throws Exception {
        List<UserService.UserInfo> userInfos = userService.getAllUsersOfDepartment(department);
        LocalDateTime issueTime = LocalDateTime.now();
        userInfos.forEach(userInfo ->
                noticeService.issueNotice(
                        userInfo.username(),
                        department,
                        noticeId,
                        noticeData.description(),
                        noticeData.message(),
                        issueTime
                )
        );

        NoticeService.NoticeInfo noticeInfo = new NoticeService.NoticeInfo(
                noticeId,
                noticeData.description(),
                "",
                false,
                issueTime.toString()
        );

        String noticeIssueFormatString = jsonParser.writeValueAsString(noticeInfo);
        userEventSender.sentNoticeToDepartment(department, noticeIssueFormatString);
    }

    @GetMapping("/admin/issuednotices/{department}")
    public ResponseEntity<String> getAllIssuedNotices(@PathVariable("department") String department) {
        try {
            List<NoticeDetailProjection> notices = noticeService.getAllNoticesForDepartment(Department.valueOf(department));

            List<NoticeShortDetail> departmentIdPairs = notices
                    .stream()
                    .map(notice -> new NoticeShortDetail(
                                    notice.getNoticeId(),
                                    notice.getIssueTime().toString(),
                                    notice.getDescription(),
                                    notice.getMessage()
                            )
                    )
                    .toList();

            return ResponseEntity.ok(
                    jsonParser.writeValueAsString(
                            new NoticesList(departmentIdPairs)
                    )
            );
        } catch (Exception e) {
            e.printStackTrace();
            return ResponseEntity.internalServerError().build();
        }
    }

    @DeleteMapping("/admin/deletenotice/{department}/{noticeId}")
    public ResponseEntity<Void> deleteNoticeInDepartment(@PathVariable("department") String department, @PathVariable("noticeId") String noticeId) {
        try {
            Department userRole = Department.valueOf(department);

            if (noticeService.deleteNoticeForDepartment(userRole, noticeId)) {
                return ResponseEntity.ok().build();
            }

            return ResponseEntity.notFound().build();
        } catch (Exception _) {
            return ResponseEntity.badRequest().build();
        }
    }

    // Remove
    @GetMapping("/send/{xyz}")
    public ResponseEntity<String> sendNotice(@PathVariable("xyz") String xyz) {
        try {
            NoticeData noticeData = new NoticeData("Hello from admin.", "Welcome user!!!!");
            String noticeId = UUID.randomUUID().toString();
            if (xyz.equals("all")) {
                for (Department department : Department.values()) {
                    issueNoticeToDepartment(department, noticeId, noticeData);
                }
            } else {
                Department department = Department.valueOf(xyz);
                issueNoticeToDepartment(department, noticeId, noticeData);
            }
        } catch (IllegalArgumentException _) {
            return ResponseEntity.badRequest().body("Department doesn't exist.");
        } catch (Exception e) {
            return ResponseEntity.internalServerError().body(e.getMessage());
        }
        return ResponseEntity.ok("Sent");
    }

    public record NoticeData(String description, String message) {
    }

    public record NoticeShortDetail(String notice_id, String issue_time, String description, String message) {
    }

    public record NoticesList(List<NoticeShortDetail> notices) {
    }
}
