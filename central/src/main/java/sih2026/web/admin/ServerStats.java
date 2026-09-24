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
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import sih2026.system.SystemStats;

@RestController
public class ServerStats {
    private final SystemStats systemStats;

    private final ObjectMapper jsonParser = new ObjectMapper();

    public ServerStats(SystemStats systemStats) {
        this.systemStats = systemStats;
    }

    @GetMapping("/admin/systemstats")
    public ResponseEntity<String> getSystemHealth() {
        try {
            return ResponseEntity.ok(jsonParser.writeValueAsString(systemStats.getStats()));
        } catch (Exception e) {
            e.printStackTrace();
            return ResponseEntity.internalServerError().build();
        }
    }
}
