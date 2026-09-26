package sih2026.web;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;

@Controller
public class HttpErrorHtmlHandler {
    @GetMapping("/404")
    public String notFound() {
        return "404.html";
    }

    @GetMapping("/5xx")
    public String internalServer() {
        return "5xx.html";
    }
}
