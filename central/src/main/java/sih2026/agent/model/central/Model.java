package sih2026.agent.model.central;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import lombok.Getter;
import lombok.Setter;
import sih2026.agent.tools.ToolManager;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;

public class Model {
    @Getter
    private final ModelConfig modelConfig;
    private final HttpClient httpClient;
    private final ModelCommunicator modelCommunicator;
    private final AtomicBoolean isShutdown;
    private final ToolManager toolManager;

    public Model(ModelConfig modelConfig, ToolManager toolManager) throws Exception {
        this.modelConfig = modelConfig;
        this.toolManager = toolManager;
        httpClient = HttpClient.newBuilder().connectTimeout(Duration.ofMinutes(1)).build();
        Class<?> clazz = Class.forName(modelConfig.getHandler_class());
        modelCommunicator = (ModelCommunicator) clazz.getDeclaredConstructor().newInstance();
        isShutdown = new AtomicBoolean(false);
    }

    public String getModelName() {
        return modelConfig.getModel_name();
    }

    public String getModelId() {
        return modelConfig.getModel_id();
    }

    public boolean isDefault() {
        return modelConfig.getIs_default();
    }

    public ModelCommunicator.Response sendQuery(String prompt, Conversation conversation) throws Exception {
        if (isShutdown()) {
            throw new IllegalStateException("Model is not running.");
        }
        String query = modelCommunicator.parseQueryToJsonString(modelConfig, prompt, conversation, toolManager);

        HttpRequest.Builder httpRequestBuilder = HttpRequest
                .newBuilder(URI.create(modelConfig.getModel_url()));

        List<ModelCommunicator.Header> headers = modelCommunicator.getRequestHeaders();

        for (ModelCommunicator.Header header : headers) {
            httpRequestBuilder = httpRequestBuilder.header(header.name(), header.value());
        }

        HttpRequest httpRequest = httpRequestBuilder

                .header("Content-Type", "application/json")

                .POST(HttpRequest.BodyPublishers.ofString(query))

                .build();

        HttpResponse<String> httpResponse = httpClient.send(httpRequest, HttpResponse.BodyHandlers.ofString());

        String rawResponse = httpResponse.body();

        IO.println("Response: \n\n\n" + rawResponse);

        return modelCommunicator.parseResponseAndGetMessage(rawResponse);
    }

    public boolean isShutdown() {
        return isShutdown.get();
    }

    public void shutdown() {
        httpClient.close();
        isShutdown.set(true);
    }

    @Getter
    @Setter
    public static class ModelConfig {
        private String model_id;
        private String model_name;
        private String model_description;
        private boolean is_default;
        private String model_url;
        private int max_tokens;
        private float temperature;
        private String handler_class;

        public boolean getIs_default() {
            return is_default;
        }

        public void setIs_default(boolean value) {
            is_default = value;
        }
    }
}