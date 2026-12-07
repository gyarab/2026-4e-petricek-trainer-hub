document.addEventListener("DOMContentLoaded", () => {
    const button = document.getElementById("fillFromPlan");
    if (!button) return;

    button.addEventListener("click", () => {
        document.querySelectorAll(".set-row input[placeholder]").forEach((input) => {
            if (input.value === "") {
                input.value = input.placeholder;
            }
        });
    });
});