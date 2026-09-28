package sih2026.agent.tools;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import org.springframework.stereotype.Service;
import sih2026.database.user.Department;

import java.util.LinkedList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@Service
public class ToolManager {
    private static final String TOOL_USAGE_FORMAT = """
            TOOL CALLING PROTOCOL
            
            You have access to tools.
            
            You MUST use the following text protocol whenever a tool is required.
            
            Never use native function calling.
            Never output OpenAI tool calls.
            Never output Harmony tool calls.
            Never output any other JSON tool-calling format.
            
            To use a tool you MUST give the normal output as it's mentioned below. DON'T USE any OTHER tool-calling format.
            The first line of your output must contains the tool_name, the second line must contain the list of documentIds of documents which you want
            to forward to the tool (empty if none) and at last you can append your message or description providing the details. Remember, tool_name and
            list of documentIds is necessary and must never be missing. If you don't want to attach any documents then simply keep the list empty,
            don't remove the list!
            
            Points to remember strictly:
            1) You can use at most one tool at a time.
            2) First line should be tool_name, the second line should be list of documentIds (empty if none) and at last your description or message.
            3) Strictly comply to the given tool usage format, failure to do that will result in serious error.
            4) Give the output exactly as the usage given below. Do not use any other tool-calling format.
            5) You can only use the tools given below. If you can perform the task using any of the given tools then just give error message.
            
            When a tool is required, output ONLY:
            
            tool_name:
            [documentId1, documentId2, ......]
            extra information or description
            
            List of available tools (you can only use the tools given below) along with their description and usage example:
            
            """;
    private final Map<String, Tool> toolMap = new ConcurrentHashMap<>();

    public void registerTool(String toolName, Tool tool) {
        if (toolMap.containsKey(toolName)) {
            throw new IllegalArgumentException("Tool with name [" + toolName + "] already exists.");
        }
        toolMap.put(toolName, tool);
    }

    public String getAllToolUsageDescription() {
        StringBuilder description = new StringBuilder(TOOL_USAGE_FORMAT);
        description.append("\n");
        for (Tool tool : toolMap.values()) {
            description.append(tool.getUsageDescription());
            description.append("\n------------------------------------------------------------\n");
        }
        return description.toString();
    }

    public List<Tool.UsageDescription> getAllToolUsageFormat() {
        List<Tool.UsageDescription> descriptions = new LinkedList<>();

        for (Tool tool : toolMap.values()) {

            descriptions.add(

                    new Tool.UsageDescription(

                            tool.getToolName(),

                            tool.getDescription(),

                            new Tool.UsageParameter(

                                    new Tool.UsageParameterValue(
                                            "array",

                                            "list of document ids, empty if none"
                                    ),

                                    new Tool.UsageParameterValue(
                                            "string",

                                            "extra information, comments or directions"
                                    )

                            ),

                            List.of("document_ids", "comments")

                    )

            );

        }

        return descriptions;
    }

    public Tool getTool(String toolName) {
        return toolMap.get(toolName);
    }

    public Tool.ToolResponse useTool(String username, Department department, String toolName, String request) throws Exception {
        if (toolMap.containsKey(toolName)) {
            throw new IllegalArgumentException("Tool with name [" + toolName + "] doesn't exist.");
        }
        return toolMap.get(toolName).performTask(username, department, request);
    }
}

/*

> Read documents

> Write code

> Use RAG


 */