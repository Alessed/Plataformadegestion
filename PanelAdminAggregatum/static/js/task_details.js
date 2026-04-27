document.addEventListener("DOMContentLoaded", function () {
  const deleteBtn = document.querySelector(".delete-btn");
  const completedBtn = document.querySelector(".complete-btn");

  // --- MARCAR COMO COMPLETADA ---
  if (completedBtn) {
    completedBtn.addEventListener("click", async function (e) {
      e.preventDefault();

      // Si está visualmente deshabilitado, no hacer nada
      if (this.classList.contains("disabled")) return;

      const taskId = this.getAttribute("data-task-id");
      const baseSeconds = parseInt(this.getAttribute("data-base-seconds")) || 0;

      console.log("Base Seconds:", baseSeconds);

      let formValues = null;

      //  PRIMER CIERRE
      if (baseSeconds === 0) {
        const { value } = await Swal.fire({
          title: "Complete Task",
          icon: "info",
          html: `
          <div style="text-align:left; margin-bottom:10px;">
            <label style="font-weight:600;">Actual time taken</label>
          </div>
          <div style="display:flex; gap:10px; justify-content:center;">
            <input id="swal-hours" class="swal2-input" type="number" placeholder="Hours" min="0">
            <input id="swal-mins" class="swal2-input" type="number" placeholder="Minutes" min="0" max="59">
          </div>
          <div style="margin-top:15px;">
            <input id="swal-doc-link" class="swal2-input" type="url" placeholder="Google Drive Link (optional)">
          </div>
        `,
          confirmButtonText: "Complete",
          confirmButtonColor: "#8dbc29",
          showCancelButton: true,
          focusConfirm: false,
          preConfirm: () => {
            const h = document.getElementById("swal-hours").value || 0;
            const m = document.getElementById("swal-mins").value || 0;

            return {
              real_hours: `${h}:${m}:00`,
              doc_link: document.getElementById("swal-doc-link").value,
            };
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
