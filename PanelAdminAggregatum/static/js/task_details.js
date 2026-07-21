document.addEventListener("DOMContentLoaded", function () {
  const deleteBtn = document.querySelector(".delete-btn");
  const completedBtn = document.querySelector(".complete-btn");

  // --- MARCAR COMO COMPLETADA ---
  if (completedBtn) {
    completedBtn.addEventListener("click", async function (e) {
      e.preventDefault();

      if (this.classList.contains("disabled")) return;

      const taskId = this.getAttribute("data-task-id");
      const baseSeconds = parseInt(this.getAttribute("data-base-seconds")) || 0;

      let formValues = null;

      // PRIMER CIERRE
      if (baseSeconds === 0) {
        const { value } = await Swal.fire({
          title: "Complete Task",
          icon: "info",
          html: `
          <div style="text-align: left; max-width: 90%; margin: 0 auto;">
            <label style="font-weight: 600; display: block; margin-bottom: 8px; color: #333;">
              Actual time taken
            </label>
            <div style="display: flex; gap: 15px; align-items: center; margin-bottom: 20px;">
              <div style="flex: 1;">
                <label style="font-size: 12px; color: #666; display: block; margin-bottom: 4px;">Hours</label>
                <input id="swal-hours" class="swal2-input" type="number" value="0" min="0" style="width: 100%; margin: 0;">
              </div>
              <div style="flex: 1;">
                <label style="font-size: 12px; color: #666; display: block; margin-bottom: 4px;">Minutes</label>
                <input id="swal-mins" class="swal2-input" type="number" value="0" min="0" max="59" style="width: 100%; margin: 0;">
              </div>
            </div>
            
            <label style="font-weight: 600; display: block; margin-bottom: 8px; color: #333;">
              Documentation Link
            </label>
            <input id="swal-doc-link" class="swal2-input" type="url" placeholder="Paste Google Drive URL here" style="width: 100%; margin: 0;">
          </div>
        `,
          customClass: {
            confirmButton: "swal-confirm-button-custom",
          },
          confirmButtonText: "Complete Task",
          confirmButtonColor: "#8dbc29",
          showCancelButton: true,
          cancelButtonText: "Cancel",
          focusConfirm: false,
          preConfirm: () => {
            const h = document.getElementById("swal-hours").value || 0;
            const m = document.getElementById("swal-mins").value || 0;
            const link = document.getElementById("swal-doc-link").value;

            return {
              real_hours: `${h}:${m}:00`,
              doc_link: link,
            };
          },
          didOpen: () => {
            // Ajustes finos para quitar márgenes automáticos de SweetAlert que rompen el diseño
            const inputs = document.querySelectorAll(".swal2-input");
            inputs.forEach((input) => {
              input.style.boxSizing = "border-box";
            });
          },
        });

        if (!value) return;
        formValues = value;
      }

      //  REAPERTURA
      else {
        const result = await Swal.fire({
          title: "Complete Task?",
          text: "All subtasks must be completed before closing.",
          icon: "question",
          showCancelButton: true,
          confirmButtonColor: "#8dbc29",
        });

        if (!result.isConfirmed) return;

        formValues = {
          real_hours: null,
          doc_link: null,
        };
      }

      try {
        const response = await fetch(`/tasks/task_completed/${taskId}/`, {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]")
              .value,
          },
          body: JSON.stringify(formValues),
        });

        const data = await response.json();

        if (response.ok) {
          await Swal.fire("Completed!", "Task updated.", "success");
          location.reload();
        } else {
          throw new Error(data.details || data.error || "Server Error");
        }
      } catch (error) {
        console.error("Error al completar:", error);
        Swal.fire(
          "Error",
          "No se pudo completar la tarea: " + error.message,
          "error",
        );
      }
    });
  }
});

// --- MANEJO DE COMENTARIOS DE AJUSTE ---

// Exponemos las funciones a 'window' para que el HTML (onclick) las detecte
window.openCommentsModal = function () {
  const commentsModal = document.getElementById("commentsModal");
  const commentsInput = document.getElementById("commentsInput");
  const commentsDisplayBox = document.getElementById("comments-display-box");

  if (commentsModal) {
    let currentText = commentsDisplayBox.innerText.trim();

    // Si no hay comentarios previos, empezamos con un guion
    if (
      currentText.includes("No adjustments registered yet.") ||
      currentText === ""
    ) {
      commentsInput.value = "- ";
    } else {
      // Si ya hay texto ("Hola"), le agregamos un Enter (\n) y un nuevo guion para el siguiente ("Hola \n - Heyyyy")
      commentsInput.value = currentText + "\n- ";
    }

    commentsModal.style.display = "block";

    // Opcional: Ponemos el cursor automáticamente al final del texto
    setTimeout(() => {
      commentsInput.focus();
      commentsInput.setSelectionRange(
        commentsInput.value.length,
        commentsInput.value.length,
      );
    }, 50);
  }
};

window.closeCommentsModal = function () {
  const commentsModal = document.getElementById("commentsModal");
  if (commentsModal) {
    commentsModal.style.display = "none";
  }
};

// Guardar comentarios (Asegúrate de que el DOM esté cargado para el listener del form)
document.addEventListener("DOMContentLoaded", function () {
  const commentsForm = document.getElementById("commentsForm");
  const commentsInput = document.getElementById("commentsInput");
  const commentsModal = document.getElementById("commentsModal");

  if (commentsForm) {
    commentsForm.addEventListener("submit", async function (e) {
      e.preventDefault();

      // En lugar de construir la URL manualmente con el ID, la leemos directamente del atributo 'data-url' de la etiqueta <form>
      const submitUrl = commentsForm.getAttribute("data-url");

      if (!submitUrl) {
        Swal.fire("Error", "Submit URL not found on form.", "error");
        return;
      }

      const newComments = commentsInput.value;
      const submitBtn = document.getElementById("saveCommentsBtn");

      try {
        submitBtn.disabled = true;
        submitBtn.innerText = "Saving...";

        const response = await fetch(submitUrl, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]")
              .value,
          },
          body: JSON.stringify({ adjustment_comments: newComments }),
        });

        // Verificamos si la respuesta falló a nivel HTTP antes de parsearla a JSON (Esto previene el error "Unexpected token '<'")
        if (!response.ok) {
          throw new Error(`HTTP error! Status: ${response.status}`);
        }

        const data = await response.json();

        // Si la vista regresa una respuesta 200, cerramos y mandamos éxito
        if (response.ok) {
          window.closeCommentsModal();

          Swal.fire({
            toast: true,
            position: "top-end",
            icon: "success",
            title: "Adjustments saved",
            showConfirmButton: false,
            timer: 1500,
          });
        }
      } catch (error) {
        console.error("Error saving comments:", error);
        Swal.fire(
          "Error",
          "Could not save comments: " + error.message,
          "error",
        );
      } finally {
        submitBtn.disabled = false;
        submitBtn.innerText = "Save Comments";
      }
    });
  }

  // Cerrar al dar clic fuera del modal
  window.addEventListener("click", function (event) {
    if (event.target === commentsModal) {
      window.closeCommentsModal();
    }
  });
});
