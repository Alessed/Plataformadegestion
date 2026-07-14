document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("addUserForm");

  form.addEventListener("submit", function (e) {
    // La validación básica de HTML5 ya está actuando con los atributos 'required'
    // Si quieres añadir un SweetAlert de "Cargando..." mientras se envía al servidor:
    Swal.fire({
      title: "Guardando...",
      text: "Por favor espera mientras se procesa el registro.",
      allowOutsideClick: false,
      didOpen: () => {
        Swal.showLoading();
      },
    });
  });
});
