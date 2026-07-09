document.addEventListener("DOMContentLoaded", function () {
  const typeSelect = document.getElementById("customer_type");
  const parentGroup = document.getElementById("parentGroup");
  const parentSelect = document.getElementById("parent");
  const subCustomersGroup = document.getElementById("subCustomersGroup");

  function toggleFields() {
    if (!typeSelect) return;

    if (typeSelect.value === "SUB") {
      if (parentGroup) parentGroup.style.display = "block";
      if (parentSelect) parentSelect.required = true;
      if (subCustomersGroup) subCustomersGroup.style.display = "none";
    } else {
      if (parentGroup) parentGroup.style.display = "none";
      if (parentSelect) {
        parentSelect.required = false;
        parentSelect.value = "";
      }
      if (subCustomersGroup) subCustomersGroup.style.display = "block";
    }
  }

  if (typeSelect) {
    typeSelect.addEventListener("change", toggleFields);
  }

  const editForm = document.getElementById("editCustomerForm");
  if (editForm) {
    editForm.addEventListener("submit", function (e) {
      e.preventDefault();

      const formData = new FormData(this);
      const submitUrl = this.getAttribute("data-url-submit");
      const redirectUrl = this.getAttribute("data-url-redirect");

      if (!submitUrl) {
        console.error("Faltan los atributos data-url en el formulario HTML.");
        return;
      }

      fetch(submitUrl, {
        method: "POST",
        body: formData,
        headers: {
          "X-Requested-With": "XMLHttpRequest",
        },
      })
        .then((response) => {
          // Manejo correcto de respuestas de error de Django (400, 500) para procesar sus JSON
          if (!response.ok) {
            return response.json().then((err) => {
              throw err;
            });
          }
          return response.json();
        })
        .then((data) => {
          if (data.status === "success") {
            // CORRECCIÓN: Alerta de éxito con SweetAlert2 antes de redirigir de forma segura
            Swal.fire({
              icon: "success",
              title: "¡Actualizado!",
              text: data.message || "Cliente modificado correctamente.",
              timer: 1500,
              showConfirmButton: false,
            }).then(() => {
              window.location.href = redirectUrl;
            });
          } else {
            Swal.fire({
              icon: "error",
              title: "Error de validación",
              text:
                data.message || "Ocurrió un problema al guardar los cambios.",
            });
          }
        })
        .catch((error) => {
          console.error("Error:", error);
          // Muestra el mensaje exacto enviado desde las validaciones de Django
          Swal.fire({
            icon: "error",
            title: "No se pudo guardar",
            text:
              error.message ||
              "Ocurrió un error inesperado al procesar la solicitud.",
          });
        });
    });
  }
});
