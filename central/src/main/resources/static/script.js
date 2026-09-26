/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

let csrf = null;
let profileData = null;

const WEBSOCKET_URL =
    (location.protocol === "https:" ? "wss://" : "ws://") +
    location.host +
    "/ws";

let noticeURL = "/topic/notice/";

const eventURL = "/user/event";

const queryURL = "/app/user/query";

const modelsFetchURL = "/models";

const chatHistoriesUrl = "/history/chats";

const chatHistoryUrl = "/history/chat/";

const chatDeleteUrl = "/history/chat/";

let departments = [];

async function getCsrfToken() {
    const response = await fetch("/csrf");
    csrf = await response.json();
    console.log("CSRF Loaded:", csrf);
    return csrf;
}


// Select both the main menu items and the user tab in the header
const tabElements = document.querySelectorAll('.menu-item, .user-tab');
const contentSections = document.querySelectorAll(".content-section");

function renderWelcomePage() {
    const welcomeWrapper = document.getElementById("welcome-wrapper");
    const welcomeOrb1 = document.querySelector(".welcome-orb-1");
    const welcomeOrb2 = document.querySelector(".welcome-orb-2");
    const welcomeBtn = document.getElementById("welcome-btn-start");

    // Subtle parallax effect on mouse movement to make the background feel alive
    if (welcomeWrapper && welcomeOrb1 && welcomeOrb2) {
        welcomeWrapper.addEventListener("mousemove", (e) => {
            // Calculate mouse position relative to the center of the screen
            const x = (e.clientX / window.innerWidth) - 0.5;
            const y = (e.clientY / window.innerHeight) - 0.5;

            // Move orbs slightly in opposite directions
            welcomeOrb1.style.transform = `translate(${x * 60}px, ${y * 60}px)`;
            welcomeOrb2.style.transform = `translate(${x * -80}px, ${y * -80}px)`;
        });

        // Reset orbs when mouse leaves the section
        welcomeWrapper.addEventListener("mouseleave", () => {
            welcomeOrb1.style.transform = `translate(0px, 0px)`;
            welcomeOrb2.style.transform = `translate(0px, 0px)`;
        });
    }

    // Button interaction (Add your custom routing/logic here)
    if (welcomeBtn) {
        welcomeBtn.addEventListener("click", () => chatStartNew());
    }
}

document.addEventListener('DOMContentLoaded', () => {
    renderWelcomePage();
    // Select DOM elements
    const sidebar = document.getElementById('sidebar');
    const toggleBtn = document.getElementById('toggle-btn');

    const chatHistorySection = document.getElementById("chat-history-section");

    const chatNewButton = document.getElementById("chat-new-btn");

    const sidebarMenuHeader = document.getElementById("sidebar-menu-header");

    // 1. Sidebar Toggle Logic
    toggleBtn.addEventListener('click', () => {
        sidebar.classList.toggle('collapsed');
        chatHistorySection.classList.toggle('collapsed');
        chatNewButton.classList.toggle('collapsed');
        sidebarMenuHeader.classList.toggle('collapsed');
    });

    // 2. Tab Click Event Listeners
    tabElements.forEach(item => {
        item.addEventListener('click', () => {
            // Remove 'active' state from all tabs
            tabElements.forEach(i => i.classList.remove('active'));

            // Add 'active' state to the clicked tab
            item.classList.add('active');

            // Retrieve which tab was clicked
            const contentId = item.getAttribute('data-tab');

            // Render the corresponding content
            renderContent(contentId);
        });
    });

    // 3. Dynamic Content Injection

    getCsrfToken().then((token) => {
        csrf = token;
        fetchProfile().then((data) => {
            profileData = data;
            let displayName = profileData.name;

            if (displayName.indexOf(" ") !== -1) {
                displayName = displayName.substring(0, displayName.index(" "));
            }

            if (displayName.length > 10) {
                displayName = displayName.substring(0, 8) + "...";
            }

            document.getElementById("profile-name").innerText = "Welcome, " + displayName;
            noticeURL = noticeURL + profileData.department;
            renderModelsList().then(() => {
                initCodeEditor();
                initWebSocket();
                chatFetchHistories();
                chatSetupEventListeners();
                fetchNotices();
            })
        })
    })
});

function showWelcomePage() {
    tabElements.forEach(i => i.classList.remove('active'));
    renderContent("welcome-page");
}

async function fetchProfile() {
    const response = await fetch("/profile");

    return await response.json()
}

function renderContent(contentId) {
    contentSections.forEach(section => {
        section.classList.remove("active");
    });

    currentChatId = "";

    if (contentId === "rag") {
        renderRagDocuments();
    } else if (contentId === "notices") {
        fetchNotices();
    } else if (contentId === "models") {
        showAllModelsDescription();
    }

    // Fade out, swap content, then fade in for dynamic transition
    //contentDisplay.style.opacity = 0;
    setTimeout(() => {
        document.getElementById(contentId).classList.add("active");
        //contentDisplay.style.opacity = 1;
    }, 150);
}


// ########################################################## Code Editor ############################################################################


// Wait for the HTML to fully load before attaching event listeners
function initCodeEditor() {
    let documentState = [];

    const languages = new Map();

    languages.set("java",
        `// Do not remove this class. Write your code inside the "main" method.

public class Run {
    public static void main(String[] args) {
        // Your code goes here
                
        System.out.println("Hello World!");
    }
}`);

    languages.set("python", `print("Hello World!")`);

    const fileInput = document.getElementById('code-doc-upload');
    const docsList = document.getElementById('code-selected-docs-list');
    const runBtn = document.getElementById('code-run-btn');
    const codeInput = document.getElementById('code-code-input');
    const languageSelect = document.getElementById('code-language-select');

    languageSelect.innerHTML = ``;

    let defaultLanguage = null;

    languages.keys().forEach(lang => {
        if (defaultLanguage === null)
            defaultLanguage = lang;

        const opt = document.createElement("option");
        opt.innerText = lang[0].toUpperCase() + lang.substring(1);
        opt.value = lang;

        opt.addEventListener("click", () => codeInput.textContent = languages.get(lang));

        languageSelect.appendChild(opt);
    });

    languageSelect.value = defaultLanguage;

    codeInput.textContent = languages.get(defaultLanguage);

    const outputContent = document.getElementById('code-output-content');
    const clearOutputBtn = document.getElementById('code-clear-output-btn');

    // Handle Clear Output Button
    clearOutputBtn.addEventListener('click', () => {
        outputContent.innerHTML = ``;
        appendOutput('Console cleared.', 'code-system');
    });

    // 1. Handle File Selection
    fileInput.addEventListener('change', (event) => {
        const files = Array.from(event.target.files);

        files.forEach(file => {
            const isDuplicate = documentState.some(doc => doc.fileObj.name === file.name);
            if (!isDuplicate) {
                documentState.push({
                    fileObj: file,
                    isUploaded: false,
                    metadata: null
                });
            }
        });

        renderSidebarList();
        fileInput.value = "";
    });

    // 2. Render Sidebar UI
    function renderSidebarList() {
        docsList.innerHTML = '';

        if (documentState.length === 0) {
            const emptyState = document.createElement('li');
            emptyState.textContent = "No documents selected";
            emptyState.style.color = "#888";
            emptyState.style.fontStyle = "italic";
            emptyState.style.paddingLeft = "16px";
            emptyState.classList.add('empty-state-item');
            docsList.appendChild(emptyState);
            return;
        }

        documentState.forEach((item, index) => {
            const li = document.createElement('li');

            const nameSpan = document.createElement('span');
            nameSpan.className = 'code-doc-name-span';
            nameSpan.textContent = item.fileObj.name;
            li.appendChild(nameSpan);

            const actionContainer = document.createElement('div');
            actionContainer.className = 'code-action-container';

            if (item.isUploaded) {
                li.classList.add('code-uploaded');
                li.title = "Uploaded";
                const checkMark = document.createElement('span');
                checkMark.textContent = '✓';
                checkMark.style.fontWeight = 'bold';
                actionContainer.appendChild(checkMark);
            } else {
                li.title = "Pending Upload";
            }

            const removeBtn = document.createElement('button');
            removeBtn.className = 'code-remove-doc-btn';
            removeBtn.innerHTML = '&times;';
            removeBtn.title = "Remove document";

            removeBtn.onclick = () => {
                documentState.splice(index, 1);
                renderSidebarList();
            };

            actionContainer.appendChild(removeBtn);
            li.appendChild(actionContainer);
            docsList.appendChild(li);
        });
    }

    // Helper function to write to the Output Panel
    function appendOutput(message, cssClass = 'code-normal') {
        const dummy = document.getElementById("dummy-output");

        if (dummy) {
            dummy.classList.add("hide");
        }

        const line = document.createElement('div');
        line.className = `code-output-line ${cssClass}`;
        line.textContent = message;
        outputContent.appendChild(line);
        // Auto-scroll to the bottom of the output
        outputContent.scrollTop = outputContent.scrollHeight;
    }

    // 3. The Run Logic
    runBtn.addEventListener('click', async () => {
        const code = codeInput.value;
        const language = languageSelect.value;

        runBtn.disabled = true;
        runBtn.innerHTML = `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 5px; animation: code-spin 1s linear infinite;"><line x1="12" y1="2" x2="12" y2="6"></line><line x1="12" y1="18" x2="12" y2="22"></line><line x1="4.93" y1="4.93" x2="7.76" y2="7.76"></line><line x1="16.24" y1="16.24" x2="19.07" y2="19.07"></line><line x1="2" y1="12" x2="6" y2="12"></line><line x1="18" y1="12" x2="22" y2="12"></line><line x1="4.93" y1="19.07" x2="7.76" y2="16.24"></line><line x1="16.24" y1="7.76" x2="19.07" y2="4.93"></line></svg> Running...`;

        if (!document.getElementById('code-spinner-style')) {
            const style = document.createElement('style');
            style.id = 'code-spinner-style';
            style.innerHTML = `@keyframes code-spin { 100% { transform: rotate(360deg); } } .empty-state-item::before { display: none !important; }`;
            document.head.appendChild(style);
        }

        appendOutput(`> Executing script in ${language}...`, 'code-system');

        try {
            for (let i = 0; i < documentState.length; i++) {
                let doc = documentState[i];
                if (!doc.isUploaded) {
                    const meta = await upload([doc.fileObj]);
                    if (meta !== null && meta.documents.length !== 0) {
                        doc.metadata = meta.documents[0];
                        doc.isUploaded = true;
                    }
                }
            }

            renderSidebarList();

            const requestDocuments = documentState
                .filter(doc => doc.isUploaded)
                .map(doc => doc.metadata);

            execute(code, language, requestDocuments, appendOutput);

        } catch (error) {
            appendOutput(`Fatal Error: ${error.message}`, 'code-error');
        } finally {
            runBtn.disabled = false;
            runBtn.innerHTML = `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 5px;"><polygon points="5 3 19 12 5 21 5 3"></polygon></svg> Run Code`;
        }
    });

    renderSidebarList();
}


// ==========================================
// EXECUTE CODE
// ==========================================

async function execute(code, language, requestDocuments, printOut) {

    if (csrf === null) {
        csrf = await getCsrfToken();
    }
    const base64Code = encodeBase64(code);

    const requestJSON = {
        "language": language,

        "base64_code": base64Code,

        "documents": requestDocuments
    };

    console.log(requestJSON);

    try {

        const response = await fetch("/execute", {
            method: "POST",
            headers: {
                "X-CSRF-TOKEN": csrf.token,

                "Content-Type": "application/json"
            },
            body: JSON.stringify(requestJSON)
        });

        const responseJSON = await response.json();

        if (responseJSON.error) {
            printOut(`Execution Failed: ${responseJSON.message}`, 'code-error');
        } else {
            for (const x of responseJSON.output.executorIntermediateOutputs) {
                if (x.error) {
                    printOut(`${decodeBase64(x.base64_message)}`, 'code-error');
                } else {
                    printOut(`${decodeBase64(x.base64_message)}`, 'code-normal');
                }
            }
        }
        // printOut(`Failed to execute)`, 'code-system')
        //printOut(`Code compiled successfully, but there is no output.`, 'code-normal');
    } catch (error) {
        console.log(error)
        printOut(`Execution Failed.`, 'code-error');
    }
}


// ########################################################## Chat interface ############################################################################


/**
 * Chat State Variables
 */
let currentChatId = "";
let chatSocket = null;
let chatSelectedFiles = [];
let currentChatDescription = "";

let selectedModelId = null;
let eventDisplayer = null;

async function renderModelsList() {
    selectedModelId = null;

    const response = await fetch(modelsFetchURL);

    if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
    }

    const models = await response.json();

    const modelListDisplay = document.getElementById("chat-model-select");
    modelListDisplay.innerHTML = ``;

    models.models.forEach(data => {
        const opt = document.createElement("option");

        opt.innerHTML = `${data.name}`;
        opt.value = data.id;

        opt.addEventListener("click", () => {
            selectedModelId = data.id;
        });

        modelListDisplay.appendChild(opt);

        if (data.is_default) {
            selectedModelId = data.id;
        }
    });

    if (selectedModelId === null)
        selectedModelId = models.models[0].id;

    modelListDisplay.value = selectedModelId;
}

/**
 * Event Listeners Setup
 */
function chatSetupEventListeners() {
    document.getElementById("chat-history-empty").addEventListener("click", _ => chatStartNew());

    // File Upload Selection
    document.getElementById('chat-file-upload').addEventListener('change', event => {
        const files = event.target.files;
        chatSelectedFiles.push(...files);
        renderChatSelectedFiles();
    });

    // Send Button
    document.getElementById('chat-send-btn').addEventListener('click', chatInitiateSend);

    // Allow Enter key to send (Shift+Enter for new line)
    document.getElementById('chat-text-input').addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            chatInitiateSend();
        }
    });
}

/**
 * WebSocket Initialization & Logic
 */
async function initWebSocket() {

    if (csrf === null) {
        csrf = await getCsrfToken();
    }

    chatSocket = new StompJs.Client({
        brokerURL: WEBSOCKET_URL,
        reconnectDelay: 5000,

        // Dynamically compute the header object using the resolved values
        connectHeaders: {
            [csrf.headerName]: csrf.token
        },

        onConnect: function () {

            console.log(
                "WebSocket connected"
            );

            socketReady = true;

            chatSocket.subscribe(noticeURL, message => {

                const data = JSON.parse(message.body);

                console.log("Notice:");
                console.log(data);

                addNotice(data);

            });

            chatSocket.subscribe(eventURL, message => {

                const responseJson = JSON.parse(message.body);

                chatHandleIncomingEvent(responseJson);

            });
        },

        onDisconnect: function () {

            console.log(
                "WebSocket disconnected"
            );

            socketReady = false;

            document.getElementById('chat-send-btn').disabled = false;

            setTimeout(
                initWebSocket,
                3000
            );
        },

        onStompError: function (frame) {
            console.error("STOMP error:", frame);
            console.log('Broker reported error: ' + frame.headers['message']);
            console.log('Additional details: ' + frame.body);

            console.log(
                "WebSocket disconnected"
            );

            document.getElementById('chat-send-btn').disabled = false;

            socketReady = false;
        },

        onerror: function (error) {

            console.error(
                "WebSocket error:",
                error
            );

            document.getElementById('chat-send-btn').disabled = false;

        },

        onclose: function () {
            console.log('Chat WebSocket Disconnected')

            document.getElementById('chat-send-btn').disabled = false;
        }
    });

    // 3. Start the connection
    chatSocket.activate();
}

function chatHandleIncomingEvent(data) {
    const chatId = data.chat_id;

    if (!(currentChatId === "" || chatId === currentChatId)) {
        return;
    }

    if (currentChatId === "") {
        currentChatId = chatId;

        addChatToHistory(currentChatDescription, chatId);

        console.log("enter");
    }

    const container = document.getElementById('chat-messages-container');

    // Clear welcome message if present
    const welcomeMsg = document.getElementById('chat-welcome-msg');
    if (welcomeMsg) welcomeMsg.remove();

    if (data.status === "error") {
        makeChatEventHidden();

        chatAppendMessage('ai', "Failed to generate response.");

        document.getElementById('chat-send-btn').disabled = false;
    } else {
        if (data.is_event) {
            if (eventDisplayer === null) {
                makeChatEventVisible();
            }

            eventDisplayer.setStatus(data.message);
        } else {
            makeChatEventHidden();

            chatAppendMessage('ai', data.message, data.documents);

            // RE-ENABLE SEND BUTTON ON FINAL RESPONSE
            document.getElementById('chat-send-btn').disabled = false;
        }
    }

}

function generateUUID() {
    if (crypto.randomUUID) {
        return crypto.randomUUID();
    }

    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(
        /[xy]/g,
        function (c) {
            const r = Math.random() * 16 | 0;
            const v = c === 'x'
                ? r
                : (r & 0x3 | 0x8);

            return v.toString(16);
        }
    );
}

/**
 * Sending Logic & Document Upload Pipeline
 */
async function chatInitiateSend() {

    if (!chatSocket || !chatSocket.connected) {
        window.alert("Websocket not connected.");
        return;
    }

    const textInputEl = document.getElementById('chat-text-input');
    const sendBtn = document.getElementById('chat-send-btn');

    const message = textInputEl.value.trim();

    if (!message) return; // Nothing to send

    // 1. Lock the send button to prevent spam
    sendBtn.disabled = true;
    textInputEl.value = ''; // clear input

    let fileMetadata = [];

    // 2. Upload Document First (if attached)
    if (chatSelectedFiles && chatSelectedFiles.length > 0) {
        try {
            fileMetadata = await upload(chatSelectedFiles);
            fileMetadata = fileMetadata.documents;
            chatSelectedFiles = [];
            renderChatSelectedFiles();
        } catch (error) {
            chatAppendEventMessage('Failed to upload document.', 'chat-error');
            sendBtn.disabled = false;
            return; // Stop flow if upload fails
        }
    }

    chatAppendMessage('user', message, fileMetadata);

    makeChatEventVisible();

    // 4. Construct Payload and Send over WebSocket
    const payload = {
        query: message,
        chat_id: currentChatId,
        message_id: generateUUID(),
        model_id: selectedModelId,
        documents: fileMetadata,
        tools: []
    };

    console.log(payload)


    eventDisplayer.setStatus("Sending query....");

    if (chatSocket.connected) {
        chatSocket.publish({
            destination: queryURL,
            body: JSON.stringify(payload)
        });

        if (!currentChatId || currentChatId === "") {
            currentChatDescription = message.length > 5 ? message.substring(0, 5) : message;
        }
    } else {
        chatAppendEventMessage('Connection lost. Please refresh.', 'chat-error');
        sendBtn.disabled = false;
        makeChatEventHidden();
    }
}

function showChatArea() {
    renderContent("chat-area");
}

/**
 * Sidebar History & Navigation
 */
function chatStartNew() {
    currentChatId = ""; // Reset ID to empty
    document.getElementById('chat-messages-container').innerHTML = `
        <div id="chat-welcome-msg" class="chat-welcome-msg">
            Start a new conversation.
        </div>
    `;
    chatHighlightActiveSidebarItem(null);
    document.getElementById('chat-send-btn').disabled = false;

    showChatArea();
}

async function showChatWithId(chatId) {
    if (currentChatId === chatId) {
        return;
    }

    console.log("Showing chats");

    currentChatId = chatId;
    chatHighlightActiveSidebarItem(chatId);

    // Clear current window
    const container = document.getElementById('chat-messages-container');
    container.innerHTML = '<div class="chat-welcome-msg">Loading chat history...</div>';

    showChatArea();

    try {
        const response = await fetch(chatHistoryUrl + chatId);

        const data = await response.json();

        container.innerHTML = ``;

        data.messages.forEach(message => {
            const msg = decodeBase64(message.base64_message);

            if (message.is_user) {
                chatAppendMessage('user', msg, message.documents);
            } else {
                chatAppendMessage('ai', msg, message.documents);
            }

        });


        container.scrollTop = container.scrollHeight;
    } catch (e) {
        container.innerHTML = '<div class="chat-welcome-msg">Failed to load chat history.</div>';
    }
}

async function chatFetchHistories() {
    // New Chat Button
    document.getElementById('chat-new-btn').addEventListener('click', chatStartNew);

    const listEl = document.getElementById('chat-history-list');

    document.getElementById("chat-history-empty").classList.remove("hide");
    try {

        const response = await fetch(chatHistoriesUrl);

        const history = await response.json();

        const previousChats = history.chats;

        if (!previousChats || previousChats.length === 0) {
            document.getElementById("chat-history-empty").classList.remove("hide");
        } else {
            document.getElementById("chat-history-empty").classList.add("hide");

            previousChats.sort((x, y) => x.creation_time.localeCompare(y.creation_time));

            previousChats.forEach(chat => {
                addChatToHistory(chat.description, chat.chat_id);
            });
        }
    } catch (e) {
        console.log(e);
    }
}

function addChatToHistory(description, chatId) {
    const listEl = document.getElementById('chat-history-list');

    document.getElementById("chat-history-empty").classList.add("hide");

    const li = document.createElement('div');
    li.className = 'chat-history-item';
    li.dataset.chatId = chatId;

    const chatDescription = document.createElement("div");
    chatDescription.className = "chat-description";
    chatDescription.innerText = description;

    const chatDeleteButton = document.createElement("button");
    chatDeleteButton.className = "chat-delete-button";
    chatDeleteButton.innerText = '-';

    chatDescription.onclick = () => showChatWithId(chatId);

    chatDeleteButton.addEventListener("click", event => {
        event.stopPropagation();

        displayModalAndAsk("You want to delete the chat?", async () => {
            try {
                const response = await fetch(chatDeleteUrl + chatId,
                    {
                        method: "DELETE",
                        headers: {
                            "X-CSRF-TOKEN": csrf.token
                        }
                    }
                );

                if (response.status !== 200) {
                    console.log(response);
                    throw new Error("Failed to delete chat.");
                }

                listEl.removeChild(li);

                if (!listEl.querySelector(".chat-history-item")) {
                    document.getElementById("chat-history-empty").classList.remove("hide");
                }

                if (currentChatId === chatId) {
                    showWelcomePage();
                }
            } catch (e) {
                console.log(e);
            }
        });
    });

    li.onclick = () => showChatWithId(chatId);

    li.appendChild(chatDescription);
    li.appendChild(chatDeleteButton);

    listEl.prepend(li);
}

function renderChatSelectedFiles() {
    const filesListDisplaySection = document.getElementById("chat-files-list-preview");

    filesListDisplaySection.innerHTML = ``;

    chatSelectedFiles.forEach(file => {
        const fileName = file.name;

        const holder = document.createElement("div");

        holder.className = "chat-file-preview";
        holder.id = "chat-file-preview";

        const nameHolder = document.createElement("span");
        nameHolder.id = "chat-file-label";
        nameHolder.innerText = fileName;

        const removeButton = document.createElement("button");
        removeButton.className = "chat-icon-btn";
        removeButton.innerText = `✖`;

        holder.appendChild(nameHolder);
        holder.appendChild(removeButton);

        removeButton.addEventListener("click", () => {
            chatSelectedFiles.splice(chatSelectedFiles.findIndex(x => x === file), 1);
            filesListDisplaySection.removeChild(holder);
            console.log(chatSelectedFiles);
        });

        filesListDisplaySection.appendChild(holder);
    });

    console.log(chatSelectedFiles);

    if (chatSelectedFiles && chatSelectedFiles.length > 0) {
        filesListDisplaySection.classList.remove('chat-hidden');
    }
}

function chatAppendMessage(role, text, documentNameIds = []) {
    if (!text) return;
    const container = document.getElementById('chat-messages-container');

    /* const row = document.createElement('div');
    row.className = `chat-message-row chat-${role}`; // 'chat-user' or 'chat-ai'

    const subHolder = document.createElement("div");
    subHolder.className = "chat-message-sub-holder";

    if (documentNameIds && documentNameIds.length > 0) {
        const filesList = document.createElement("div");

        filesList.className = "chat-message-box-files-list";

        documentNameIds.forEach(x => {
            const fileName = x.document_name;

            const holder = document.createElement("div");

            holder.className = "chat-message-box-file";
            holder.id = "chat-message-box-file";

            const nameHolder = document.createElement("span");
            nameHolder.id = "chat-message-box-file-label";
            nameHolder.innerText = fileName;

            const downloadButton = document.createElement("button");
            downloadButton.className = "chat-box-download-file-btn";
            downloadButton.innerText = `⭳`;

            holder.appendChild(nameHolder);
            holder.appendChild(downloadButton);

            downloadButton.addEventListener("click", () => {
                displayModalAndAsk("You want to download [" + fileName + "]?", async () => {

                    try {
                        const response = await fetch(documentDownloadUrl + documentId, {
                            method: "GET",
                        });

                        if (!response.ok)
                            throw new Error("Network response was not ok");
                        await saveResponseAsFile(response, x.document_name);
                    } catch (e) {
                        console.log(e);
                    }
                });
            });

            filesList.appendChild(holder);
        });

        subHolder.appendChild(filesList);
    }

    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble';
    bubble.innerText = text;

    subHolder.appendChild(bubble);
    row.appendChild(subHolder);

    */


    const sender = role;
    const row = document.createElement('div');
    row.className = `department-user-chat-message-row department-user-chat-row-${sender}`; // sender must be 'user' or 'ai'

    // Bubble Container
    const bubble = document.createElement('div');
    bubble.className = `department-user-chat-bubble department-user-chat-bubble-${sender}`;
    bubble.innerText = text;

    // Handle Attachments
    if (documentNameIds && documentNameIds.length > 0) {
        documentNameIds.forEach(att => {
            const attBox = document.createElement('div');
            attBox.className = 'department-user-chat-attachment-box';

            const downloadButtonFormat = `departmentUserChatDownload("${att.document_name}","${att.document_id}")`;
            attBox.innerHTML = `
          <div class="department-user-chat-attachment-info">
            <span class="department-user-chat-attachment-name">${att.document_name}</span>
          </div>
        `;
            const downloadButton = document.createElement("button");
            downloadButton.className = "department-user-chat-download-btn"
            downloadButton.addEventListener("click", () => {
                displayModalAndAsk("You want to download [" + att.document_name + "] ?",
                    () => departmentUserChatDownload(att.document_name, att.document_id))
            });
            downloadButton.innerText = "Download";

            attBox.appendChild(downloadButton);

            bubble.appendChild(attBox);
        });
    }

    row.appendChild(bubble);
    container.appendChild(row);

    // Scroll to bottom
    container.scrollTop = container.scrollHeight;
}

function chatAppendEventMessage(text, customClass = '') {
    const container = document.getElementById('chat-messages-container');
    const div = document.createElement('div');
    div.className = `chat-event-text ${customClass}`;
    div.innerText = text;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

function chatHighlightActiveSidebarItem(chatId) {
    document.querySelectorAll('.chat-history-item').forEach(el => {
        el.classList.remove('chat-active');
        if (el.dataset.chatId === chatId) {
            el.classList.add('chat-active');
        }
    });
}


function makeChatEventVisible() {

    if (document.getElementById("chat-event-main-widget-container") !== null) {
        return;
    }

    const x = document.createElement("div");

    x.id = "chat-event-main-widget-container";

    x.className = "chat-event-main-widget-container";

    x.innerHTML = `

        <div id="chat-event-main-widget" class="chat-event-wrapper">
        <!-- Animated Loader Graphic -->
        <div class="chat-event-loader-container">
            <div class="chat-event-spinner-glow"></div>
            <div class="chat-event-spinner"></div>
        </div>

        <!-- Dynamic Text Display -->
        <div class="chat-event-text-container">
            <span id="chat-event-dynamic-text" class="chat-event-status-text">Initializing...</span>
        </div>

        <!-- Action Button (e.g., Stop Generating)
        <button id="chat-event-stop-btn" class="chat-event-action-btn">
            <div class="chat-event-btn-indicator"></div>
            Stop
        </button> -->
        </div>`;

    document.getElementById("chat-messages-container").appendChild(x);

    eventDisplayer = {
        textElement: document.getElementById('chat-event-dynamic-text'),
        widgetElement: document.getElementById('chat-event-main-widget'),
        stopButton: document.getElementById('chat-event-stop-btn'),

        /**
         * Updates the text with a smooth crossfade/slide animation
         * @param {string} newText - The new status text to display
         */
        setStatus: function (newText) {
            if (!this.textElement) return;

            // 1. Add fade-out class to start transition
            this.textElement.classList.add('chat-event-fade-out');

            // 2. Wait for fade-out to finish, then change text and prepare fade-in
            setTimeout(() => {
                this.textElement.textContent = newText;

                // Swap classes to trigger the fade-in upward animation
                this.textElement.classList.remove('chat-event-fade-out');
                this.textElement.classList.add('chat-event-fade-in');

                // Force a reflow so the browser registers the class change
                void this.textElement.offsetWidth;

                // 3. Remove fade-in class to settle the element into default state
                this.textElement.classList.remove('chat-event-fade-in');
            }, 200); // This timing should match the CSS transition duration
        },

        /**
         * Hides the entire widget
         */
        hide: function () {
            if (this.widgetElement) {
                this.widgetElement.style.opacity = '0';
                this.widgetElement.style.pointerEvents = 'none';
                setTimeout(() => {
                    this.widgetElement.style.display = 'none';
                }, 300);
            }
        },

        /**
         * Shows the entire widget
         */
        show: function () {
            if (this.widgetElement) {
                this.widgetElement.style.display = 'inline-flex';
                // Small delay to allow display change to register before animating opacity
                setTimeout(() => {
                    this.widgetElement.style.opacity = '1';
                    this.widgetElement.style.pointerEvents = 'auto';
                }, 10);
            }
        }
    };
}

function makeChatEventHidden() {
    const x = document.getElementById("chat-event-main-widget-container");

    if (x !== null) {
        document.getElementById("chat-messages-container").removeChild(x);
    }

    eventDisplayer = null;

}


/*
##############################################################   RAG   ###############################################################

 */


const ragDocumentsFetchUrl = "/rag/documents";
const ragDocumentUploadUrl = "/rag/upload";
const ragDocumentDeleteUrl = "/rag/delete/";
const ragDocumentDownloadUrl = "/rag/download/";


const fileInput = document.getElementById('rag-file-input');
const uploadBtn = document.getElementById('rag-upload-btn');
const ragDocList = document.getElementById('rag-doc-list');
// Attach event listener
uploadBtn.addEventListener('click', handleRagUpload);

// Mock initial data (Replace with a fetch call to get actual DB documents on load)
let ragDocuments = [];

async function fetchRagDocuments() {
    try {
        const response = await fetch(ragDocumentsFetchUrl);

        const documents = await response.json();

        return documents.documents;
    } catch (e) {
        console.log(e);
    }
}

// Function to render the list of documents
async function renderRagDocuments() {
    console.log("Rendering RAG documents.");

    ragDocList.innerHTML = '<li class="rag-empty-msg">Fetching documents....</li>';

    ragDocuments = await fetchRagDocuments();

    if (!ragDocuments || ragDocuments.length === 0) {
        ragDocList.innerHTML = '<li class="rag-empty-msg">No documents in database.</li>';
        return;
    }

    ragDocuments.sort((x, y) => y.creation_time.localeCompare(x.creation_time));

    ragDocList.innerHTML = ``;

    ragDocuments.forEach(doc => {
        const li = document.createElement('li');
        li.className = 'rag-doc-item';

        const nameSpan = document.createElement('span');
        nameSpan.className = 'rag-doc-name';
        nameSpan.textContent = doc.document_name;

        const deleteBtn = document.createElement('button');
        deleteBtn.className = 'rag-delete-btn';
        deleteBtn.textContent = 'Remove';
        deleteBtn.addEventListener("click", (event) => {
            event.stopPropagation();
            displayModalAndAsk("You want to delete [" + doc.document_name + "] from knowledge base ?",
                () => removeRagDocument(doc.document_id, li));
        });

        li.onclick = () => {
            displayModalAndAsk("You want to download [" + doc.document_name +
                "]?", async () => {
                    try {
                        const response = await fetch(ragDocumentDownloadUrl + doc.document_id,
                            {
                                method: "GET",
                            });

                        if (response.ok) {
                            await saveResponseAsFile(response, doc.document_name);
                        }
                    } catch (e) {
                        console.log(e);
                    }
                }
            );
        };

        li.appendChild(nameSpan);
        li.appendChild(deleteBtn);
        ragDocList.appendChild(li);
    });
}

// Function to handle the upload button click
async function handleRagUpload() {
    const files = fileInput.files;

    if (files.length === 0) {
        alert('Please select a file to add to the RAG database.');
        return;
    }

    // --- REPLACE THIS BLOCK WITH YOUR ACTUAL API CALL ---
    // Example logic:
    // const formData = new FormData();
    // for(let file of files) { formData.append('files', file); }
    //

    const formData = new FormData();

    for (const file of files) {
        formData.append("files", file);
    }

    fileInput.value = ''; // Clear the input

    try {
        console.log("Uploading");
        const response = await fetch(ragDocumentUploadUrl, {
            method: 'POST',
            headers: {
                "X-CSRF-TOKEN": csrf.token,
            },
            body: formData
        });

        if (response.ok) {
            renderRagDocuments(); // Update the UI
        }
    } catch (e) {
        console.log(e)
    }
}

// Function to handle document removal
async function removeRagDocument(id, holder) {

    try {
        console.log("Hello");

        const response = await fetch(ragDocumentDeleteUrl + id, {
            method: "DELETE",
            headers: {
                "X-CSRF-TOKEN": csrf.token,
            }
        });

        await response.body;

        ragDocuments = ragDocuments.filter(doc => doc.document_id !== id);

        console.log(ragDocuments);

        if (!ragDocuments || ragDocuments.length === 0) {
            ragDocList.innerHTML = '<li class="rag-empty-msg">No documents in database.</li>';
        } else {
            ragDocList.removeChild(holder);
        }
    } catch (e) {
        console.log(e);
    }
}


/*
##############################################################  Notice  ###############################################################
 */


const listContainer = document.getElementById('notice-list-container');
const listView = document.getElementById('notice-list-view');
const detailView = document.getElementById('notice-detail-view');
const backBtn = document.getElementById('notice-btn-back');
const unreadBadge = document.getElementById('notice-unread-count');

const detailContent = document.getElementById('notice-detail-content');
const loader = document.getElementById('notice-loading-spinner');

// Detail View Elements
const detailDesc = document.getElementById('notice-detail-desc');
const detailMeta = document.getElementById('notice-detail-meta');
const detailMsg = document.getElementById('notice-detail-msg');

const noticesFetchUrl = "/notices/all";
const noticeFetchUrl = "/notice/";

const noticeIndicator = document.getElementById("notice-indicator");

// --- MOCK INITIAL DATA ---
// Replace this array with your initial API call to load the list
let noticesData = [];

// --- MOCK BACKEND FETCH ---
// Replace this function with your actual backend call (e.g., fetch(`/api/notice/${id}`))
const fetchNoticeFromBackend = async (id) => {
    const response = await fetch(noticeFetchUrl + id);

    if (response.ok) {
        return await response.json();
    }
};

async function fetchNotices() {
    const response = await fetch(noticesFetchUrl);

    noticesData = [];

    console.log(response)

    if (response.ok) {
        const notices = await response.json();

        noticesData = notices.notices;

        checkAndIndicateUnseenNotice();

        renderNoticeList();

        console.log(noticesData);
    }
}

function addNotice(data) {
    noticesData.push(data);

    renderNoticeList();

    flashNewNoticeArrival();
}

function checkAndIndicateUnseenNotice() {
    if (noticesData.some(noticeData => !noticeData.seen)) {
        indicateUnseenNotice();
    } else {
        hideUnseenNoticeIndicator();
    }
}

// Render the list of notices
const renderNoticeList = () => {
    listContainer.innerHTML = '';
    let unreadCount = 0;

    detailView.classList.replace('notice-view-active', 'notice-view-hidden');
    listView.classList.replace('notice-view-hidden', 'notice-view-active');

    if (!noticesData || noticesData.length === 0) {
        listContainer.innerHTML = '<div class="department-notice-empty">No issued notices.</div>';
    } else {
        noticesData.sort((x, y) => y.time.localeCompare(x.time));

        noticesData.forEach(notice => {
            if (!notice.seen) unreadCount++;

            const itemDiv = document.createElement('div');
            itemDiv.className = 'notice-item';
            itemDiv.onclick = () => handleNoticeClick(notice.notice_id);

            const statusClass = notice.seen ? 'notice-status-seen' : 'notice-status-unseen';

            itemDiv.innerHTML = `
                <div class="notice-status-indicator ${statusClass}"></div>
                <div class="notice-item-content">
                    <h4 class="notice-item-desc">${notice.description}</h4>
                    <p class="notice-item-time">${formatDateTime(notice.time)}</p>
                </div>
            `;
            listContainer.appendChild(itemDiv);
        });
    }

    unreadBadge.textContent = `${unreadCount} Unread`;
    unreadBadge.style.display = 'block';
};

// Handle clicking a notice from the list
const handleNoticeClick = async (id) => {
    // Toggle Views
    listView.classList.replace('notice-view-active', 'notice-view-hidden');
    detailView.classList.replace('notice-view-hidden', 'notice-view-active');

    // Show loader, hide content temporarily
    detailContent.classList.add('notice-view-hidden');
    loader.classList.remove('notice-view-hidden');

    // Mark as seen locally immediately for better UX
    const noticeIndex = noticesData.findIndex(n => n.notice_id === id);

    if (noticeIndex !== -1 && !noticesData[noticeIndex].seen) {
        noticesData[noticeIndex].seen = true;
        // Note: You might want to trigger an async background call to your backend here to update the 'seen' status in your database.
    }

    checkAndIndicateUnseenNotice();

    // Fetch data from backend
    try {
        const fullNotice = await fetchNoticeFromBackend(id);

        // Populate Detail View
        detailDesc.textContent = fullNotice.description;
        detailMeta.textContent = `Issued on: ${formatDateTime(fullNotice.time)}`;
        detailMsg.textContent = fullNotice.message;

        // Hide loader, show content
        loader.classList.add('notice-view-hidden');
        detailContent.classList.remove('notice-view-hidden');
        detailContent.classList.add('notice-view-active');
    } catch (error) {
        console.error("Failed to fetch notice details:", error);
        detailDesc.textContent = "Error loading notice.";
        loader.classList.add('notice-view-hidden');
        detailContent.classList.remove('notice-view-hidden');
    }
};

function indicateUnseenNotice() {
    noticeIndicator.classList.remove("hidden");
}

function hideUnseenNoticeIndicator() {
    noticeIndicator.classList.add("hidden");
}

function flashNewNoticeArrival() {
    checkAndIndicateUnseenNotice();

    let count = 3;

    function flashRed() {
        noticeIndicator.style.fill = "#FF1744";

        if (count) {
            count--;
            setTimeout(() => flashGreen(), 700);
        }

    }

    function flashGreen() {
        noticeIndicator.style.fill = "#12c836";
        setTimeout(() => flashRed(), 700);
    }

    flashGreen();

    console.log("Flashing");
}

// Handle Back Button
backBtn.addEventListener('click', () => {
    // Re-render list to reflect updated "seen" statuses
    renderNoticeList();

    detailView.classList.replace('notice-view-active', 'notice-view-hidden');
    listView.classList.replace('notice-view-hidden', 'notice-view-active');
});


/*
################################### Extra ####################################
 */


// ==========================================
// ###############################################################  UPLOAD FILES  #########################################################
// ==========================================

async function upload(files) {

    if (csrf === null) {
        await getCsrfToken();
    }

    const formData = new FormData();

    files.forEach(file => {
        console.log(`[System] Uploading ${file.name}...`);
        formData.append("files", file);
    });

    try {
        const response = await fetch("/upload", {
            method: "POST",
            headers: {
                "X-CSRF-TOKEN": csrf.token,
            },
            body: formData
        });

        if (!response.ok) {
            throw new Error("Upload failed");
        }

        const result = await response.json();
        console.log(result);

        return result;
    } catch (error) {
        console.error(error);
        return null;
    }
}


// ############################################################ Download ##############################################################

async function saveResponseAsFile(response, fileName) {
    try {

        // 1. Convert response to a Blob
        const blob = await response.blob();

        // 2. Create a local object URL for the blob
        const url = window.URL.createObjectURL(blob);

        // 3. Create a temporary <a> element
        const a = document.createElement("a");
        a.href = url;
        a.download = fileName; // Set the desired file name here
        document.body.appendChild(a);

        // 4. Trigger the download
        a.click();

        // 5. Clean up
        a.remove();
        window.URL.revokeObjectURL(url);
        return response.status;
    } catch (e) {
        console.log(e)
    }
}


function encodeBase64(str) {
    const bytes = new TextEncoder().encode(str);

    let binary = "";
    bytes.forEach(byte => {
        binary += String.fromCharCode(byte);
    });

    return btoa(binary);
}

function decodeBase64(base64) {
    const binary = atob(base64);

    const bytes = Uint8Array.from(binary, char => char.charCodeAt(0));

    return new TextDecoder().decode(bytes);
}

/*
           Modal
 */
/**
 * Displays a modal with a query and executes a callback if the user clicks OK.
 *
 * @param {string} query - The question or text to display to the user.
 * @param {function} callback - The function to execute if the user clicks 'OK'.
 */
function displayModalAndAsk(query, callback) {
    // Get modal elements
    const overlay = document.getElementById('query-modal-overlay');
    const textElement = document.getElementById('query-modal-text');
    const btnOk = document.getElementById('query-modal-btn-ok');
    const btnCancel = document.getElementById('query-modal-btn-cancel');

    // Set the query text
    textElement.textContent = query;

    // Show the modal by removing the hidden class
    overlay.classList.remove('query-modal-hidden');

    // Helper function to hide modal and clean up listeners
    function hideModal() {
        overlay.classList.add('query-modal-hidden');
        // Clear onclick handlers to prevent memory leaks or duplicate triggers
        btnOk.onclick = null;
        btnCancel.onclick = null;
    }

    // Attach event to OK button
    btnOk.onclick = function () {
        hideModal();
        if (typeof callback === 'function') {
            callback();
        }
    };

    // Attach event to Cancel button
    btnCancel.onclick = function () {
        hideModal();
    };
}


function formatDateTime(time) {
    const date = new Date(time);

    return date.toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        hour12: true
    });
}