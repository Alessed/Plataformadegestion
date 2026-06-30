document.addEventListener("DOMContentLoaded", function () {
  //Funcion marcar como completado
  const completeBtn = document.querySelector(".complete-project-btn");

  if (completeBtn) {
    completeBtn.addEventListener("click", function () {
      const projectId = this.dataset.projectId;

      Swal.fire({
        title: "¿Finalizar proyecto?",
        text: "Esta acción validará que todas las tareas estén terminadas e inactivará el proyecto.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#27ae60",
        cancelButtonColor: "#d33",
        confirmButtonText: "Sí, finalizar",
        cancelButtonText: "Cancelar",
      }).then((result) => {
        if (result.isConfirmed) {
          // Llamada al servidor
          fetch(`/projects/complete/${projectId}/`, {
            method: "PUT",
            headers: {
              "X-CSRFToken": document.querySelector(
                "[name=csrfmiddlewaretoken]",
              ).value,
              "Content-Type": "application/json",
            },
          })
            .then((response) => response.json())
            .then((data) => {
              if (data.error) {
                Swal.fire("Error", data.error, "error");
              } else {
                Swal.fire("¡Éxito!", data.message, "success").then(() =>
                  location.reload(),
                ); // Recargamos para ver los cambios
              }
            })
            .catch((error) => {
              Swal.fire("Error", "Hubo un problema con la petición.", "error");
            });
        }
      });
    });
  }

  // Botón para cambiar el estado activo/inactivo del proyecto
  const toggleStatusBtn = document.querySelector(".toggle-status-btn");
  if (toggleStatusBtn) {
    toggleStatusBtn.addEventListener("click", async function (event) {
      const projectId = this.getAttribute("data-project-id");
      const isActive =
        this.querySelector("span").textContent.includes("Inactive");
      const statusText = isActive ? "inactive" : "active";

      const result = await Swal.fire({
        title: `Mark as ${statusText}?`,
        text: `Are you sure you want to mark the proyect as ${statusText}?`,
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#3085d6",
        cancelButtonColor: "#d33",
        confirmButtonText: "Yes, change it",
        cancelButtonText: "Cancel",
      });
      if (result.isConfirmed) {
        // Obtener el token CSRF
        const csrfToken = document.querySelector(
          "[name=csrfmiddlewaretoken]",
        ).value;
        try {
          // Enviar solicitud para cambiar el estado del proyecto
          const response = await fetch(
            `/projects/change_activity/${projectId}/`,
            {
              method: "UPDATE",
              headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken,
              },
            },
          );
          if (!response.ok) {
            throw new Error(
              "An error occurred while changing the project status",
            );
          } else {
            await Swal.fire(
              "Updated!",
              `The proyect has been marked as ${statusText}.`,
              "success",
            );

            location.href = "/projects/";
          }
        } catch (error) {
          console.error("Error:", error);
          await Swal.fire({
            title: "Something went wrong!",
            text: "Please try again later.",
            icon: "error",
          });
        }
      }
    });
  }

  // Botón para eliminar el proyecto
  const deleteBtn = document.querySelector(".delete-btn");
  if (deleteBtn) {
    deleteBtn.addEventListener("click", async function (event) {
      const result = await Swal.fire({
        title: "Are you sure?",
        text: "You won't be able to revert this!",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        cancelButtonColor: "#3085d6",
        confirmButtonText: "Yes, delete this project!",
      });

      if (result.isConfirmed) {
        projectId = this.getAttribute("data-project-id");

        try {
          const response = await fetch(
            `/projects/delete_project/${projectId}/`,
            {
              method: "DELETE",
              headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": document.querySelector(
                  "[name=csrfmiddlewaretoken]",
                ).value,
              },
            },
          );

          if (!response.ok) {
            if (response.status === 400) {
              const data = await response.json();
              await Swal.fire({
                title: "Something went wrong!",
                text: "Try again in a few seconds.",
                icon: "error",
              });
              return;
            } else {
              throw new Error(`HTTP error! status: ${response.status}`);
            }
          } else {
            await Swal.fire({
              title: "Deleted!",
              text: "The project has been deleted successfully!",
              icon: "success",
            });
            location.href = "/projects/";
          }
        } catch (error) {
          console.error("Error:", error);
          await Swal.fire({
            title: "Something went wrong!",
            text: "Please try again later.",
            icon: "error",
          });
        }
      }
    });
  }
});
