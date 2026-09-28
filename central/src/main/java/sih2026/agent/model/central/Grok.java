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

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import org.springframework.http.HttpHeaders;
import sih2026.agent.tools.Tool;
import sih2026.agent.tools.ToolManager;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedList;
import java.util.List;

public class Grok implements ModelCommunicator {
    private static final String CONFIG_FILE = "grok_config.json";
    private final ObjectMapper jsonParser;
    private final Config config;

    Grok() throws Exception {
        jsonParser = new ObjectMapper();
        jsonParser.configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);
        jsonParser.configure(SerializationFeature.INDENT_OUTPUT, true);

        String configString = Files.readString(Path.of(CONFIG_FILE));

        config = jsonParser.readValue(configString, Config.class);
    }

    @Override
    public String parseQueryToJsonString(Model.ModelConfig modelConfig, String prompt, Conversation conversation, ToolManager toolManager) throws Exception {
        List<Message> messages = new LinkedList<>();

        messages.add(new Message("system", prompt));

        messages.addAll(
                conversation
                        .messages()
                        .stream()
                        .map(
                                message ->
                                        new Message(
                                                message.role(),
                                                message.content()
                                        )
                        ).toList()
        );

        LlmQuery llmQuery = new LlmQuery(

                modelConfig.getModel_name(),

                messages,

                getLlmTool(toolManager),

                modelConfig.getTemperature(),

                modelConfig.getMax_tokens(),

                false
        );

        IO.println(jsonParser.writeValueAsString(llmQuery));

        return jsonParser.writeValueAsString(llmQuery);
    }

    private List<LlmTool> getLlmTool(ToolManager toolManager) {
        List<Tool.UsageDescription> descriptions = toolManager.getAllToolUsageFormat();

        List<LlmTool> tools = new LinkedList<>();

        for (Tool.UsageDescription description : descriptions) {

            tools.add(

                    new LlmTool(

                            "function",

                            new LlmToolFunction(

                                    description.tool_name(),

                                    description.description(),

                                    new LlmToolParameter(
                                            "object",

                                            description.parameters(),

                                            description.required_parameter_names()
                                    )

                            )

                    )

            );

        }

        return tools;
    }

    @Override
    public List<Header> getRequestHeaders() {
        return List.of(
                new Header(
                        HttpHeaders.AUTHORIZATION,
                        "Bearer " + config.api_key()
                )
        );
    }

    @Override
    public Response parseResponseAndGetMessage(String response) throws Exception {
        IO.println(response);
        LlmResponse llmResponse = jsonParser.convertValue(jsonParser.readTree(response).findPath("message"), LlmResponse.class);

        if (llmResponse.tool_calls() != null) {

            LlmResponseToolFunction function = llmResponse
                    .tool_calls()
                    .getFirst()
                    .function();

            LlmResponseToolFunctionParameters parameters =
                    jsonParser.readValue(
                            function.arguments(),

                            LlmResponseToolFunctionParameters.class
                    );

            StringBuilder documentIds = new StringBuilder("[");

            parameters.document_ids().forEach(x -> documentIds.append(x).append(","));

            if (documentIds.length() > 1) {
                documentIds.deleteCharAt(documentIds.length() - 1);
            }

            documentIds.append("]");

            return new Response(
                    llmResponse.role(),

                    function.name()
                            .concat(":\n")
                            .concat(documentIds.toString())
                            .concat("\n")
                            .concat(parameters.comments())
            );

        }

        return new Response(llmResponse.role(), llmResponse.content());
    }

    record LlmToolParameter(String type, Object properties, List<String> required) {
    }

    record LlmToolFunction(String name, String description, LlmToolParameter parameters) {
    }

    record LlmTool(String type, LlmToolFunction function) {
    }

    record LlmQuery(String model, List<Message> messages, List<LlmTool> tools, float temperature,
                    int max_tokens,
                    boolean stream) {
    }

    record Message(String role, String content) {
    }

    record LlmResponseToolFunctionParameters(List<String> document_ids, String comments) {
    }

    record LlmResponseToolFunction(String name, String arguments) {
    }

    record LlmResponseTool(String id, String type, LlmResponseToolFunction function) {
    }

    record LlmResponse(String role, String content, List<LlmResponseTool> tool_calls) {
    }

    record Config(String api_key) {
    }
}
// openai/gpt-oss-20b
// openai/gpt-oss-120b
// https://api.x.ai/v1/chat/completions