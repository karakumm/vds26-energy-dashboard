// When someone presses "Show on dashboard", close the Key findings panel so the charts are visible again.
// Dash loads every file in the assets folder by itself, so nothing else is needed.
document.addEventListener("click", event => {
    if (event.target.closest(".show")) event.target.closest("details").open = false;
});
