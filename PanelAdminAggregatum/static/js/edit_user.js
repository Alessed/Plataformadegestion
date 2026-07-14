document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("editUserForm");

  if (form) {
    form.addEventListener("submit", function (e) {
      const submitBtn = form.querySelector(".btn-submit");

      // Disparar un modal de carga fluido
      Swal.fire({
        title: "Actualizando...",
        text: "Guardando los cambios en el servidor.",
        allowOutsideClick: false,
        showConfirmButton: false,
        willOpen: () => {
          Swal.showLoading();
        },
      });

      // Deshabilitar el botón para prevenir múltiples envíos de datos
      submitBtn.disabled = true;
      submitBtn.style.opacity = "0.7";
      submitBtn.innerHTML =
        '<i class="fas fa-spinner fa-spin"></i> Processing...';
    });
  }
});
