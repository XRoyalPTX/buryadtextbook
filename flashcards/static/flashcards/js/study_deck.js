document.addEventListener("DOMContentLoaded", function () {
    const dataElement = document.getElementById("flashcards-data");
    const stage = document.getElementById("flashcard-stage");
    if (!dataElement || !stage) {
        return;
    }

    const originalCards = JSON.parse(dataElement.textContent || "[]");
    if (!originalCards.length) {
        return;
    }

    let deckOrder = originalCards.slice();
    let currentIndex = 0;
    let isFlipped = false;
    let isShuffled = false;
    let definitionFirst = false;

    const frontLabel = document.getElementById("fc-front-label");
    const backLabel = document.getElementById("fc-back-label");
    const frontText = document.getElementById("fc-front-text");
    const backText = document.getElementById("fc-back-text");
    const counterEl = document.getElementById("fc-counter");
    const progressBar = document.getElementById("fc-progress-fill");
    const prevBtn = document.getElementById("fc-prev-btn");
    const nextBtn = document.getElementById("fc-next-btn");
    const flipBtn = document.getElementById("fc-flip-btn");
    const shuffleBtn = document.getElementById("fc-shuffle-btn");
    const swapSidesBtn = document.getElementById("fc-swap-btn");
    const restartBtn = document.getElementById("fc-restart-btn");

    const labelTerm = stage.dataset.labelTerm || "Термин";
    const labelDefinition = stage.dataset.labelDefinition || "Перевод / определение";

    function renderCard(resetFlip) {
        if (resetFlip) {
            isFlipped = false;
            stage.classList.remove("is-flipped");
        }

        const card = deckOrder[currentIndex];
        if (definitionFirst) {
            frontLabel.textContent = labelDefinition;
            frontText.textContent = card.definition;
            backLabel.textContent = labelTerm;
            backText.textContent = card.term;
        } else {
            frontLabel.textContent = labelTerm;
            frontText.textContent = card.term;
            backLabel.textContent = labelDefinition;
            backText.textContent = card.definition;
        }

        const total = deckOrder.length;
        counterEl.textContent = (currentIndex + 1) + " / " + total;
        const pct = Math.round(((currentIndex + 1) / total) * 100);
        progressBar.style.width = pct + "%";

        prevBtn.disabled = currentIndex === 0;
        nextBtn.disabled = currentIndex === total - 1;
    }

    function toggleFlip() {
        isFlipped = !isFlipped;
        stage.classList.toggle("is-flipped", isFlipped);
    }

    function goPrev() {
        if (currentIndex > 0) {
            currentIndex -= 1;
            renderCard(true);
        }
    }

    function goNext() {
        if (currentIndex < deckOrder.length - 1) {
            currentIndex += 1;
            renderCard(true);
        }
    }

    function shuffleArray(arr) {
        const copy = arr.slice();
        for (let i = copy.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            const temp = copy[i];
            copy[i] = copy[j];
            copy[j] = temp;
        }
        return copy;
    }

    stage.addEventListener("click", toggleFlip);
    if (flipBtn) {
        flipBtn.addEventListener("click", toggleFlip);
    }
    if (prevBtn) {
        prevBtn.addEventListener("click", goPrev);
    }
    if (nextBtn) {
        nextBtn.addEventListener("click", goNext);
    }

    if (shuffleBtn) {
        shuffleBtn.addEventListener("click", function () {
            isShuffled = !isShuffled;
            shuffleBtn.classList.toggle("active", isShuffled);
            deckOrder = isShuffled ? shuffleArray(originalCards) : originalCards.slice();
            currentIndex = 0;
            renderCard(true);
        });
    }

    if (swapSidesBtn) {
        swapSidesBtn.addEventListener("click", function () {
            definitionFirst = !definitionFirst;
            swapSidesBtn.classList.toggle("active", definitionFirst);
            renderCard(true);
        });
    }

    if (restartBtn) {
        restartBtn.addEventListener("click", function () {
            currentIndex = 0;
            renderCard(true);
        });
    }

    document.addEventListener("keydown", function (e) {
        const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : "";
        if (tag === "input" || tag === "textarea" || tag === "select") {
            return;
        }
        if (e.code === "Space") {
            e.preventDefault();
            toggleFlip();
        } else if (e.code === "ArrowLeft") {
            goPrev();
        } else if (e.code === "ArrowRight") {
            goNext();
        }
    });

    renderCard(true);
});
