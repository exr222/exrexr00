document.addEventListener('DOMContentLoaded', () => {
    // --- DOM Elements ---
    const listNav = document.querySelector('.lists-nav');
    const listTitle = document.getElementById('list-title');
    const taskList = document.getElementById('task-list');
    const taskInput = document.getElementById('task-input');
    const addTaskBtn = document.getElementById('add-task-btn');

    // --- Application State ---
    let state = {
        lists: {
            "المهام اليومية": [],
            "الخطط المستقبلية": [],
        },
        activeList: "المهام اليومية",
    };

    // --- Functions ---

    /**
     * Renders the entire application based on the current state.
     */
    function render() {
        // Update sidebar active class
        document.querySelectorAll('.list-item').forEach(item => {
            if (item.dataset.listName === state.activeList) {
                item.classList.add('active');
            } else {
                item.classList.remove('active');
            }
        });

        // Update main content title
        listTitle.textContent = state.activeList;

        // Clear current tasks
        taskList.innerHTML = '';

        // Render tasks for the active list
        const activeTasks = state.lists[state.activeList] || [];
        activeTasks.forEach(task => {
            const li = document.createElement('li');
            li.dataset.taskId = task.id;
            if (task.completed) {
                li.classList.add('completed');
            }

            li.innerHTML = `
                <div class="task-checkbox"></div>
                <span class="task-text">${task.text}</span>
                <button class="delete-btn"><i class="fas fa-trash-alt"></i></button>
            `;
            taskList.appendChild(li);
        });

        // Focus input
        taskInput.focus();
    }

    /**
     * Saves the current state to local storage.
     */
    function saveState() {
        localStorage.setItem('todoState', JSON.stringify(state));
    }

    /**
     * Loads state from local storage.
     */
    function loadState() {
        const savedState = localStorage.getItem('todoState');
        if (savedState) {
            state = JSON.parse(savedState);
        }
    }

    /**
     * Handles adding a new task.
     */
    function handleAddTask() {
        const text = taskInput.value.trim();
        if (text) {
            const newTask = {
                id: Date.now(),
                text: text,
                completed: false,
            };
            state.lists[state.activeList].push(newTask);
            taskInput.value = '';
            saveState();
            render();
        }
    }

    /**
     * Handles clicks within the task list for completion or deletion.
     */
    function handleTaskListClick(e) {
        const taskId = e.target.closest('li')?.dataset.taskId;
        if (!taskId) return;

        const numericTaskId = parseInt(taskId, 10);

        if (e.target.matches('.delete-btn, .delete-btn i')) {
            // Delete task
            state.lists[state.activeList] = state.lists[state.activeList].filter(
                task => task.id !== numericTaskId
            );
        } else {
            // Toggle completion
            const task = state.lists[state.activeList].find(
                t => t.id === numericTaskId
            );
            if (task) {
                task.completed = !task.completed;
            }
        }

        saveState();
        render();
    }

    /**
     * Handles switching between lists.
     */
    function handleSwitchList(e) {
        const listName = e.target.closest('.list-item')?.dataset.listName;
        if (listName && listName !== state.activeList) {
            state.activeList = listName;
            saveState(); // Save the active list change
            render();
        }
    }

    // --- Event Listeners ---
    listNav.addEventListener('click', handleSwitchList);
    addTaskBtn.addEventListener('click', handleAddTask);
    taskInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            handleAddTask();
        }
    });
    taskList.addEventListener('click', handleTaskListClick);

    // --- Initial Load ---
    loadState();
    render();
});
