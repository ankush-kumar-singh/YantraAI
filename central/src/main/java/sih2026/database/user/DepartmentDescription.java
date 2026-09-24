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

public class DepartmentDescription {
    public static String getDepartmentDescriptionFor(Department department) {
        return switch (department) {
            case ADMIN -> "Manages all departments";
            case IT -> "Responsible for network management";
            case QUALITY_CONTROL -> "Responsible for quality control";
            case SECURITY -> "Responsible for all department security";
            case MAINTENANCE -> "Responsible for maintenance of software";
            case SOFTWARE -> "Responsible for software development";
        };
    }
}
