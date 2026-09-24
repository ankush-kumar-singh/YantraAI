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

import java.time.LocalDateTime;

public interface NoticeDetailProjection {
    String getNoticeId();

    LocalDateTime getIssueTime();

    String getDescription();

    String getMessage();
}
