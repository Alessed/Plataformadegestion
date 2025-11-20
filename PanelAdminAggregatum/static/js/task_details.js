document.addEventListener("DOMContentLoaded", function () {
  const completedBtn = document.querySelector(".complete-btn");
  const deleteBtn = document.querySelector(".delete-btn");

  if (
    completedBtn &&
    !completedBtn.disabled &&
    !completedBtn.classList.contains("disabled")
  ) {
    completedBtn.addEventListener("click", async function (e) {
      e.preventDefault();
      const result = await Swal.fire({
        title: "Are you sure?",
        text: "You can edit this task later!",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#8dbc29",
        cancelButtonColor: "#d33",
        confirmButtonText: "Yes, set completed this task!",
      });

      if (result.isConfirmed) {
        if (this.disabled || this.classList.contains("disabled")) {
          return;
        }

        const taskId = this.getAttribute("data-task-id");

        try {
          const response = await fetch(`/tasks/task_completed/${taskId}/`, {
            method: "PUT",
            headers: {
              "Content-Type": "application/json",
              "X-CSRFToken": document.querySelector(
                "[name=csrfmiddlewaretoken]"
              ).value,
            }
          });

          if (!response.ok) {
            if (response.status === 400) {
              const data = await response.json();
              await Swal.fire({
                title: "Something went wrong!",
                text: data.message,
                icon: "error",
              });
              return;
            } else {
              throw new Error(`HTTP error! status: ${response.status}`);
            }
          }

          // Mostrar éxito
          await Swal.fire({
            title: "Completed!",
            text: "This task has been completed successfully!",
            icon: "success",
          });

          // Redirigir
          location.href = "/tasks/";
        } catch (error) {
          console.error("Error:", error);
          alert("Something went wrong. Try again in a few seconds.");
        }
      }
    });
  }

  if (deleteBtn) {
    deleteBtn.addEventListener("click", async function (event) {
      const result = await Swal.fire({
        title: "Are you sure?",
        text: "You won't be able to revert this!",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#8dbc29",
        cancelButtonColor: "#d33",
        confirmButtonText: "Yes, delete this task!",
      });

      if (result.isConfirmed) {
        const taskId = this.getAttribute("data-task-id");

        try {
          const response = await fetch(`/tasks/delete_task/${taskId}/`, {
            method: "DELETE",
            headers: {
              "Content-Type": "application/json",
              "X-CSRFToken": document.querySelector(
                "[name=csrfmiddlewaretoken]"
              ).value,
            }
          });

          if (!response.ok) {
            await Swal.fire({
              title: "Something went wrong!",
              text: "Try again in a few seconds.",
              icon: "error",
            });
          }
          // Mostrar éxito
          await Swal.fire({
            title: "Deleted!",
            text: "This task has been deleted successfully!",
            icon: "success",
          });

          // Redirigir
          location.href = "/tasks/";
        } catch (error) {
          console.error("Error:", error);
          alert("Something went wrong. Try again in a few seconds.");
        }
      }
    });
  }
});
