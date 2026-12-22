const form = document.getElementById("meetingForm");
const meetingText = document.getElementById("meetingText");
const charCount = document.getElementById("charCount");

const submitButton = document.getElementById("submitButton");
const exampleButton = document.getElementById("exampleButton");
const copyButton = document.getElementById("copyButton");

const errorMessage = document.getElementById("errorMessage");
const emptyState = document.getElementById("emptyState");
const loadingState = document.getElementById("loadingState");
const resultContent = document.getElementById("resultContent");
const resultPanel = document.getElementById("resultPanel");

const summaryText = document.getElementById("summaryText");
const taskList = document.getElementById("taskList");

const meetingDate = document.getElementById("meetingDate");

const today = new Date();

const year = today.getFullYear();
const month = String(today.getMonth() + 1).padStart(2, "0");
const day = String(today.getDate()).padStart(2, "0");

meetingDate.value = `${year}-${month}-${day}`;

let currentResult = null;
let isLoading = false;

function showError(message, fieldError = false) {
    errorMessage.textContent = message;
    errorMessage.hidden = false;

    if (fieldError) {
        meetingText.setAttribute("aria-invalid", "true");
        meetingText.focus();
    }
}


function clearError() {
    errorMessage.hidden = true;
    meetingText.removeAttribute("aria-invalid");
}


function setLoading(loading) {
    isLoading = loading;

    submitButton.disabled = loading;
    exampleButton.disabled = loading;
    meetingText.readOnly = loading;
    meetingDate.disabled = loading;
    loadingState.hidden = !loading;
    emptyState.hidden = loading || currentResult !== null;
    resultContent.hidden = loading || currentResult === null;

    copyButton.disabled = loading || currentResult === null;

    resultPanel.setAttribute("aria-busy", String(loading));

    submitButton.textContent = loading
        ? "Обработка..."
        : "Создать резюме";
}

function handleInput() {
    charCount.textContent =
        `${meetingText.value.length} / ${meetingText.maxLength}`;

    clearError();

    currentResult = null;
    copyButton.textContent = "Копировать";

    setLoading(false);
}


meetingText.addEventListener("input", handleInput);
meetingDate.addEventListener("change", handleInput);

exampleButton.addEventListener("click", () => {
    meetingText.value =
        "Договорились выпустить первую версию в пятницу. " +
        "Аня подготовит макет, Борис проверит форму.";

    handleInput();
});

function renderResult(data) {
    summaryText.textContent = data.summary;
    taskList.replaceChildren();

    if (data.tasks.length === 0) {
        const message = document.createElement("li");

        message.textContent = "На встрече не обсуждались задачи.";

        taskList.appendChild(message);

        return;
    }

    for (const task of data.tasks) {
        const card = document.createElement("li");
        card.className = "task-card";

        const description = document.createElement("h3");
        description.textContent = task.description;

        card.appendChild(description);

        if (task.assignee) {
            const assignee = document.createElement("p");

            assignee.className = "task-meta";
            assignee.textContent =
                `Ответственный: ${task.assignee}`;

            card.appendChild(assignee);
        }

        if (task.deadline) {
            const deadline = document.createElement("p");

            deadline.className = "task-meta";
            deadline.textContent = `Срок: ${formatDeadline(task.deadline)}`;

            card.appendChild(deadline);
        }

        taskList.appendChild(card);
    }
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    if (isLoading) {
        return;
    }

    clearError();

    const text = meetingText.value.trim();

    if (!text) {
        showError("Введите текст встречи.", true);
        return;
    }

    if (text.length > 10000) {
        showError("Максимальная длина — 10000 символов.", true);
        return;
    }
    if (!meetingDate.value) {
        showError("Укажите дату встречи.");
        meetingDate.focus();
        return;
    }

    currentResult = null;
    setLoading(true);

    const controller = new AbortController();

    const timeout = setTimeout(
        () => controller.abort(),
        45000
    );

    try {
        const response = await fetch("/api/summarize", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

        body: JSON.stringify({
    text: text,
    meeting_date: meetingDate.value
        }),
            signal: controller.signal
        });

        const data = await response.json();

        if (!response.ok) {
            showError(
                typeof data.detail === "string"
                    ? data.detail
                    : "Не удалось обработать запрос."
            );

            return;
        }

        renderResult(data);
        currentResult = data;

    } catch (error) {
        if (error.name === "AbortError") {
            showError(
                "Время ожидания истекло. Попробуйте ещё раз."
            );
        } else {
            showError(
                "Не удалось обработать запрос. " +
                "Проверьте соединение и попробуйте ещё раз."
            );
        }

    } finally {
        clearTimeout(timeout);
        setLoading(false);
    }
});

copyButton.addEventListener("click", async () => {
    if (!currentResult) {
        return;
    }

    const lines = [
        "Резюме встречи",
        currentResult.summary,
        "",
        "Задачи"
    ];

    if (currentResult.tasks.length === 0) {
        lines.push("На встрече не обсуждались задачи.");
    }

    for (const task of currentResult.tasks) {
        lines.push(`- ${task.description}`);

        if (task.assignee) {
            lines.push(`  Ответственный: ${task.assignee}`);
        }

        if (task.deadline) {
            lines.push(`  Срок: ${formatDeadline(task.deadline)}`);
        }
    }

    try {
        await navigator.clipboard.writeText(lines.join("\n"));

        copyButton.textContent = "Скопировано!";

    } catch {
        copyButton.textContent = "Не удалось скопировать";
    }

    setTimeout(() => {
        copyButton.textContent = "Копировать";
    }, 2000);
});

function formatDeadline(value) {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);

    if (match) {
        return `${match[3]}.${match[2]}.${match[1]}`;
    }

    return value;
}

const themeButton = document.getElementById("themeButton");

const THEME_KEY = "meeting-brief-theme";

let theme = window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";

try {
    const savedTheme = localStorage.getItem(THEME_KEY);

    if (savedTheme === "dark" || savedTheme === "light") {
        theme = savedTheme;
    }
} catch {
    // Используем системную тему, если хранилище недоступно.
}


function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;

    themeButton.textContent = theme === "dark"
        ? "Светлая тема"
        : "Тёмная тема";
}


applyTheme(theme);


themeButton.addEventListener("click", () => {
    theme = theme === "dark" ? "light" : "dark";

    applyTheme(theme);

    try {
        localStorage.setItem(THEME_KEY, theme);
    } catch {
        // Переключение работает без сохранения настройки.
    }
});