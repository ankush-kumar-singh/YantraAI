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

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import sih2026.agent.Agent;
import sih2026.agent.model.central.ModelManager;

import java.util.List;

@RestController
public class ModelsList {
    private final Agent agent;

    public ModelsList(Agent agent) {
        this.agent = agent;
    }

    @GetMapping("/models")
    public Models getModelsList() {
        return new Models(agent.getModels());
    }

    public record Models(List<ModelManager.ModelData> models) {
    }
}
