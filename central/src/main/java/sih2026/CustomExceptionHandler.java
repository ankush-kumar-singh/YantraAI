package sih2026;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import jakarta.servlet.http.HttpServletResponse;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.servlet.resource.NoResourceFoundException;

import java.io.IOException;

@ControllerAdvice
@RestControllerAdvice
public class CustomExceptionHandler {
    @ExceptionHandler(NoResourceFoundException.class)
    public void handleNotFoundException(HttpServletResponse httpServletResponse) {
        try {
            httpServletResponse.sendRedirect("/404");
        } catch (IOException _) {
        }
    }

    @ExceptionHandler(Exception.class)
    public void handleException(HttpServletResponse httpServletResponse) {
        try {
            httpServletResponse.sendRedirect("/5xx");
        } catch (IOException _) {
        }
    }
}
