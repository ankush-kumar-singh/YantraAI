package sih2026.database.user;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

public record UserData(
        String username,
        String password,
        Department department,
        String name,
        String dob,
        String phone_number,
        String email,
        String position
) {
}
