document.addEventListener("DOMContentLoaded", () => {

    // ============================================================
    // === VARIABLES DEL SISTEMA DE CHIPS
    // ============================================================
    const selectedContainer = document.getElementById("selectedUsers");
    const userList = document.getElementById("userList");
    const searchInput = document.getElementById("user-search");

    // ============================================================
    // === CREAR / ELIMINAR CHIPS (SINCRONIZADO CON CHECKBOX)
    // ============================================================
    if (userList) {
        userList.addEventListener("change", e => {
            if (e.target.tagName === "INPUT") {
                const checkbox = e.target;
                const username = checkbox.parentElement.querySelector("span").textContent;
                const userId = checkbox.value;

                if (checkbox.checked) {
                    // Crear chip
                    const chip = document.createElement("div");
                    chip.classList.add("user-chip");
                    chip.dataset.userId = userId;
                    chip.innerHTML = `
                        ${username}
                        <span class="remove-chip">&times;</span>
                        <input type="hidden" name="members" value="${userId}">
                    `;
                    selectedContainer.appendChild(chip);
                } else {
                    // Eliminar chip
                    const chip = selectedContainer.querySelector(`[data-user-id="${userId}"]`);
                    if (chip) chip.remove();
                }
            }
        });
    }

    // ============================================================
    // === ELIMINAR CHIP MANUALMENTE (Y DESMARCAR CHECKBOX)
    // ============================================================
    if (selectedContainer) {
        selectedContainer.addEventListener("click", e => {
            if (e.target.classList.contains("remove-chip")) {
                const chip = e.target.parentElement;
                const userId = chip.dataset.userId;

                // Desmarcar checkbox
                const checkbox = userList.querySelector(`input[value="${userId}"]`);
                if (checkbox) checkbox.checked = false;

                chip.remove();
            }
        });
    }

    // ============================================================
    // === BÚSQUEDA DE USUARIOS EN TIEMPO REAL
    // ============================================================
    if (searchInput) {
        searchInput.addEventListener("input", e => {
            const text = e.target.value.toLowerCase();

            userList.querySelectorAll(".user-item").forEach(item => {
                const username = item.dataset.username;
                item.style.display = username.includes(text) ? "flex" : "none";
            });
        });
    }

    // ============================================================
    // === ENVÍO DEL FORMULARIO POR AJAX (SweetAlert)
    // ============================================================
    const form = document.getElementById("editProjectForm");
    const submitBtn = document.querySelector(".submit-btn");

    form.addEventListener("submit", async function (e) {
        e.preventDefault();

        submitBtn.disabled = true;
        submitBtn.innerText = "Updating...";

        const formData = new FormData(form);

        try {
            const teamId = form.dataset.teamId;

            const response = await fetch(`/teams/update/${teamId}/`, {
                method: "POST",
                body: formData,
            });
            const data = await response.json();

            if (response.ok && data.status === "success") {
                Swal.fire({
                    title: "Team updated!",
                    text: data.message,
                    icon: "success",
                    timer: 1500,
                    showConfirmButton: false
                });

                setTimeout(() => {
                    window.location.href = "/teams/";
                }, 1500);

            } else {
                throw new Error(data.error || "Something went wrong");
            }

        } catch (error) {
            Swal.fire({
                title: "Error",
                text: error.message,
                icon: "error"
            });
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerText = "Update Team";
        }
    });


    // Botón para eliminar el team
    const deleteBtn = document.querySelector('.delete-btn');
    // const projectId = this.getAttribute('data-team-id');
    if (deleteBtn) {
        deleteBtn.addEventListener('click', async function(event) {
            const result =  await Swal.fire({
                title: "Are you sure?",
                text: "You won't be able to revert this!",
                icon: "warning",
                showCancelButton: true,
                confirmButtonColor: "#d33",
                cancelButtonColor: "#3085d6",
                confirmButtonText: "Yes, delete this team!",
            });

            if(result.isConfirmed){
                projectId = this.getAttribute('data-team-id');

                try{
                    const response = await fetch(`/teams/delete/${projectId}/`, {
                        method: 'DELETE',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
                        }
                    });

                    if (!response.ok) {
                        if(response.status === 400){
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
                    }else{
                        await Swal.fire({
                        title: "Deleted!",
                        text: "The team has been deleted successfully!",
                        icon: "success",
                    });
                    location.href = "/teams/";
                    }
                }catch (error) {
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
