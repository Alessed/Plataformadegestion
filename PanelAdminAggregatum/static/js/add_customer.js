document.addEventListener("DOMContentLoaded", function () {
  const typeSelect = document.getElementById("customer_type");
  const parentGroup = document.getElementById("parentGroup");
  const parentSelect = document.getElementById("parent");
  const subCustomersGroup = document.getElementById("subCustomersGroup");

  function toggleFields() {
    if (!typeSelect) return;

    if (typeSelect.value === "SUB") {
      // CORRECCIÓN: Se cambió .style.style.display por .style.display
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
    toggleFields(); // Ejecución inicial al cargar el formulario
  }

  // Manejo del envío del formulario mediante Fetch API
  const customerForm = document.getElementById("customerForm");
  if (customerForm) {
    customerForm.addEventListener("submit", function (e) {
      e.preventDefault();

      const formData = new FormData(this);

      // Obtención segura de las rutas configuradas en el formulario HTML
      const submitUrl = this.getAttribute("data-url-submit");
      const redirectUrl = this.getAttribute("data-url-redirect");

      if (!submitUrl || !redirectUrl) {
        console.error(
          "Faltan las URLs de destino en los atributos de datos del formulario.",
        );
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
          if (!response.ok) {
            return response.json().then((err) => {
              throw err;
            });
          }
          return response.json();
        })
        .then((data) => {
          if (data.status === "success") {
            // Alerta visual con SweetAlert2 para mantener consistencia con el módulo de edición
            Swal.fire({
              icon: "success",
              title: "¡Guardado!",
              text:
                data.message || "El cliente ha sido registrado exitosamente.",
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
                data.message || "Hubo un inconveniente al guardar el registro.",
            });
          }
        })
        .catch((error) => {
          console.error("Fetch Error:", error);
          Swal.fire({
            icon: "error",
            title: "Operación fallida",
            text:
              error.message ||
              "Ocurrió un error inesperado al procesar la solicitud.",
          });
        });
    });
  }
});
