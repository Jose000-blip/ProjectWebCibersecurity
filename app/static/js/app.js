document.addEventListener("click", async (event) => {
  const removeButton = event.target.closest("[data-delete]");
  const voteButton = event.target.closest("[data-vote]");
  const button = removeButton || voteButton;
  if (!button) return;
  if (removeButton && !window.confirm("¿Confirmas esta acción?")) return;
  button.disabled = true;
  try {
    const response = await fetch(button.dataset.delete || button.dataset.vote, {
      method: removeButton ? "DELETE" : "PATCH",
      headers: { Accept: "application/json" }
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "No se pudo completar la acción.");
    if (removeButton) {
      const card = button.closest(".content-card, .solution-card");
      if (card) card.remove();
    } else {
      button.textContent = `+1 Útil (${result.solucion.votos_utiles})`;
    }
  } catch (error) {
    window.alert(error.message);
    button.disabled = false;
  }
});

document.addEventListener("change", (event) => {
  const input = event.target.closest("#evidence-file");
  if (!input) return;
  const feedback = document.getElementById("evidence-feedback");
  const file = input.files[0];
  input.setCustomValidity("");
  feedback.textContent = "";
  if (!file) return;
  const allowed = /\.(jpe?g|png|gif|webp)$/i.test(file.name);
  const underLimit = file.size <= 5 * 1024 * 1024;
  if (!allowed) {
    input.setCustomValidity("Selecciona un archivo JPEG, PNG, GIF o WebP.");
    feedback.textContent = "Formato permitido: JPEG, PNG, GIF o WebP.";
  } else if (!underLimit) {
    input.setCustomValidity("La imagen debe ser de 5 MB o menos.");
    feedback.textContent = "La imagen supera el límite de 5 MB.";
  } else {
    feedback.textContent = `${file.name} · ${(file.size / 1024).toFixed(0)} KB · listo para adjuntar`;
  }
});
