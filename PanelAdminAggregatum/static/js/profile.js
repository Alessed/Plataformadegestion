document.addEventListener("DOMContentLoaded", () => {

    const editBtn = document.getElementById("editToggle");
    const saveBtn = document.getElementById("saveChanges");
    const cancelBtn = document.getElementById("cancelChanges");

    const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;

    const infoBoxes = document.querySelectorAll(".info-box");

    let editing = false;

    editBtn.addEventListener("click", () => {
        editing = !editing;
        infoBoxes.forEach(box => {
            if (editing) box.classList.add("editing");
            else box.classList.remove("editing");
        });

        if (editing) {
            editBtn.style.display = "none";
            saveBtn.style.display = "block";
            cancelBtn.style.display = "block";
        } else {
            editBtn.style.display = "block";
            saveBtn.style.display = "none";
            cancelBtn.style.display = "none";
        }
    });

    saveBtn.addEventListener("click", () => {

        const data = {
            username: document.getElementById("edit-username").value,
            email: document.getElementById("edit-email").value,
            first_name: document.getElementById("edit-firstname").value,
            last_name: document.getElementById("edit-lastname").value,
            // password: document.getElementById("edit-password").value
        };

        fetch("/profile/update/", {
            method: "POST",
            headers: {
                "X-CSRFToken": csrfToken,
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        })
        .then(r => r.json())
        .then(resp => {

            if (resp.status === "ok") {
                Swal.fire("Saved!", "Your profile has been updated.", "success")
                    .then(() => location.reload());
            } else {
                Swal.fire("Error", resp.message, "error");
            }

        });
    });

});
