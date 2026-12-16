document.addEventListener("DOMContentLoaded", () => {
    const table = document.getElementById("exerciseTable");
    if (!table) return;

    const tbody = table.tBodies[0];
    const rows = Array.from(tbody.querySelectorAll("tr[data-name]"));
    const noResults = document.getElementById("noResults");
    const searchInput = document.getElementById("exerciseSearch");
    const countLabel = document.getElementById("resultCount");
    const resetButton = document.getElementById("resetFilters");

    const state = {
        query: "",
        filters: { category: new Set(), muscle: new Set(), tracking: new Set() },
        sort: { key: "name", dir: 1 },
    };

    const normalize = (text) =>
        text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

    rows.forEach((row) => {
        row.dataset.search = normalize(row.dataset.name + " " + row.dataset.muscle);
    });

    function isFiltered() {
        return (
            state.query.trim() !== "" ||
            Object.values(state.filters).some((set) => set.size > 0)
        );
    }

    function updateHeaders() {
        table.querySelectorAll("th[data-col]").forEach((th) => {
            const col = th.dataset.col;
            th.classList.toggle(
                "sorted-asc",
                state.sort.key === col && state.sort.dir === 1
            );
            th.classList.toggle(
                "sorted-desc",
                state.sort.key === col && state.sort.dir === -1
            );
            th.classList.toggle(
                "has-filter",
                Boolean(state.filters[col] && state.filters[col].size)
            );
        });
    }

    function apply() {
        const query = normalize(state.query.trim());
        let visible = 0;

        rows.forEach((row) => {
            let show = row.dataset.search.includes(query);
            for (const key in state.filters) {
                const chosen = state.filters[key];
                if (chosen.size > 0 && !chosen.has(row.dataset[key])) show = false;
            }
            row.hidden = !show;
            if (show) visible += 1;
        });

        const { key, dir } = state.sort;
        rows.sort(
            (a, b) =>
                dir * a.dataset[key].localeCompare(b.dataset[key], "cs") ||
                a.dataset.name.localeCompare(b.dataset.name, "cs")
        );
        rows.forEach((row) => tbody.insertBefore(row, noResults));

        noResults.hidden = visible !== 0;
        countLabel.textContent = visible;
        resetButton.hidden = !isFiltered();
        updateHeaders();
    }

    let openMenu = null;

    function closeMenu() {
        if (openMenu) {
            openMenu.remove();
            openMenu = null;
        }
    }

    function menuButton(text, onClick) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = text;
        button.addEventListener("click", onClick);
        return button;
    }

    function uniqueValues(key) {
        const values = new Set(rows.map((row) => row.dataset[key]).filter(Boolean));
        return Array.from(values).sort((a, b) => a.localeCompare(b, "cs"));
    }

    function buildMenu(th) {
        const col = th.dataset.col;
        const menu = document.createElement("div");
        menu.className = "col-menu";

        menu.append(
            menuButton("Řadit A až Z", () => {
                state.sort = { key: col, dir: 1 };
                apply();
                closeMenu();
            }),
            menuButton("Řadit Z až A", () => {
                state.sort = { key: col, dir: -1 };
                apply();
                closeMenu();
            })
        );

        if (state.filters[col]) {
            const list = document.createElement("div");
            list.className = "col-menu-list";

            uniqueValues(col).forEach((value) => {
                const label = document.createElement("label");
                const box = document.createElement("input");
                box.type = "checkbox";
                box.checked = state.filters[col].has(value);
                box.addEventListener("change", () => {
                    if (box.checked) state.filters[col].add(value);
                    else state.filters[col].delete(value);
                    apply();
                });
                label.append(box, value);
                list.append(label);
            });
            menu.append(list);

            menu.append(
                menuButton("Zrušit filtr tohoto sloupce", () => {
                    state.filters[col].clear();
                    apply();
                    closeMenu();
                })
            );
        }
        return menu;
    }

    table.querySelectorAll("th[data-col]").forEach((th) => {
        th.querySelector(".th-button").addEventListener("click", (event) => {
            event.stopPropagation();
            const wasOpen = openMenu && openMenu.parentElement === th;
            closeMenu();
            if (wasOpen) return;
            openMenu = buildMenu(th);
            th.append(openMenu);
        });
    });

    document.addEventListener("click", (event) => {
        if (openMenu && !openMenu.contains(event.target)) closeMenu();
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") closeMenu();
    });

    searchInput.addEventListener("input", () => {
        state.query = searchInput.value;
        apply();
    });

    resetButton.addEventListener("click", () => {
        state.query = "";
        searchInput.value = "";
        Object.values(state.filters).forEach((set) => set.clear());
        apply();
    });

    apply();
});
