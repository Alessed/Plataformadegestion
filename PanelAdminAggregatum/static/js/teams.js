// FUNCION SALIR DE UN TEAM
document.addEventListener('DOMContentLoaded', function() {    
    // Seleccionar TODOS los botones
    const leaveButtons = document.querySelectorAll('.leave-btn');

    leaveButtons.forEach(function(button) {
        button.addEventListener('click', async function(event) {
            const result = await Swal.fire({
                title: "Are you sure?",
                text: "You won't be able to revert this!",
                icon: "warning",
                showCancelButton: true,
                confirmButtonColor: "#d33",
                cancelButtonColor: "#3085d6",
                confirmButtonText: "Yes, leave this team!",
            });

            if (result.isConfirmed) {
                const teamId = this.getAttribute('data-team-id');
                console.log("Team ID:", teamId);

                try {
                    const response = await fetch(`/teams/leave/${teamId}/`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
                            'X-Requested-With': 'XMLHttpRequest'
                        }
                    });

                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }

                    await Swal.fire({
                        title: "Success!",
                        text: "You have left the team!",
                        icon: "success",
                    });

                    location.href = "/teams/";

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
    });
    // === Referencias al DOM ===
  const searchInput = document.querySelector(".search-input");
  const filtersBtn = document.querySelector(".filters-btn");
  const gridViewBtn = document.querySelector(".grid-view");
  const listViewBtn = document.querySelector(".list-view");
  const projectsList = document.querySelector(".projects-list");
  const projectCards = document.querySelectorAll(".project-card");

  // Animar tarjetas al cargar
  projectCards.forEach((card, index) => {
    card.style.setProperty('--i', index);
  });

  // === Estado de filtros activos ===
  let activeFilters = {
    status: null,
    progress: null
  };

  // === Función: Buscar equipos ===
  function searchProjects() {
    const searchTerm = searchInput.value.toLowerCase().trim();
    const projectCards = document.querySelectorAll(".project-card");
  
    projectCards.forEach(card => {
      const projectTitle = card.querySelector(".project-title").textContent.toLowerCase();
      
      // Buscar elemento del cliente de forma más segura
    //   const customerElement = card.querySelector(".detail-item:nth-child(2) span");
    //   const projectCustomer = customerElement ? customerElement.textContent.toLowerCase() : "";
      
      const shouldShow = projectTitle.includes(searchTerm) || projectCustomer.includes(searchTerm);
  
    //   const statusElement = card.querySelector(".project-status");
    //   const progressElement = card.querySelector(".percentage");
  
      let matchesStatus = true;
      let matchesProgress = true;
  
      if (activeFilters.status) {
        const projectStatus = statusElement.textContent.toLowerCase().trim();
        matchesStatus = projectStatus === activeFilters.status;
      }
  
      if (activeFilters.progress) {
        const progressText = progressElement.textContent;
        const progress = parseInt(progressText);
        const [min, max] = activeFilters.progress.split("-").map(Number);
        matchesProgress = progress >= min && progress <= max;
      }
  
      card.style.display = (shouldShow && matchesStatus && matchesProgress) ? "" : "none";
    });
  }

  // === Función: Mostrar panel de filtros ===
  function toggleFiltersPanel() {
    const existingPanel = document.querySelector(".filters-panel");
    if (existingPanel) {
      existingPanel.remove();
      return;
    }

    const filtersPanel = document.createElement("div");
    filtersPanel.className = "filters-panel";

    filtersPanel.innerHTML = `
      <div class="filter-group">
        <h4>Status</h4>
        <div class="filter-options">
          <label><input type="radio" name="name" value="all" checked> All</label>
        </div>
      </div>
      <div class="filter-actions">
        <button class="apply-filters-btn">Apply</button>
        <button class="reset-filters-btn">Reset</button>
      </div>
    `;

    filtersBtn.parentNode.insertBefore(filtersPanel, filtersBtn.nextSibling);

    filtersPanel.querySelector(".apply-filters-btn").addEventListener("click", applyFilters);
    filtersPanel.querySelector(".reset-filters-btn").addEventListener("click", resetFilters);
  }

  // === Función: Aplicar filtros ===
  function applyFilters() {
    const statusFilter = document.querySelector('input[name="name"]:checked').value;
    const progressFilter = document.querySelector('input[name="progress"]:checked').value;

    activeFilters.status = statusFilter !== "all" ? statusFilter : null;
    // activeFilters.progress = progressFilter !== "all" ? progressFilter : null;

    searchProjects();

    const filtersPanel = document.querySelector(".filters-panel");
    if (filtersPanel) filtersPanel.remove();
  }

  // === Función: Resetear filtros ===
  function resetFilters() {
    activeFilters.status = null;
    activeFilters.progress = null;

    document.querySelectorAll('input[name="status"][value="all"], input[name="progress"][value="all"]').forEach(input => {
      input.checked = true;
    });

    searchProjects();

    const filtersPanel = document.querySelector(".filters-panel");
    if (filtersPanel) filtersPanel.remove();
  }

  // === Función: Cambiar vista (grid / list) ===
  function toggleViewMode(viewType) {
    if (viewType === "grid") {
      projectsList.classList.remove("list-mode");
      projectsList.classList.add("grid-mode");
      gridViewBtn.classList.add("active");
      listViewBtn.classList.remove("active");

      // Restaurar animaciones después de cambiar a vista de cuadrícula
      projectCards.forEach((card, index) => {
        card.style.animation = 'none';
        card.offsetHeight; // Forzar reflow
        card.style.animation = '';
        card.style.setProperty('--i', index);
      });
    } else {
      projectsList.classList.remove("grid-mode");
      projectsList.classList.add("list-mode");
      listViewBtn.classList.add("active");
      gridViewBtn.classList.remove("active");

      // Animar los elementos al cambiar a vista de lista
      projectCards.forEach((card, index) => {
        card.style.animation = 'none';
        card.offsetHeight; // Forzar reflow
        card.style.animation = '';
        card.style.setProperty('--i', index);
      });
    }
  }

// === Eventos ===
if (filtersBtn) filtersBtn.addEventListener("click", toggleFiltersPanel);
if (gridViewBtn && listViewBtn) {
  gridViewBtn.addEventListener("click", () => toggleViewMode("grid"));
  listViewBtn.addEventListener("click", () => toggleViewMode("list"));
}

// Evento de busqueda en el input
if (searchInput) {
  searchInput.addEventListener("input", function(event){
    if (event.target.value.trim() !== "") {
      searchProjects();
    }else{
      const projectCards = document.querySelectorAll(".project-card");
      projectCards.forEach(card => card.style.display = "");
    }
  });

  
}

  // Cerrar panel de filtros al hacer clic fuera
  document.addEventListener("click", function (event) {
    const filtersPanel = document.querySelector(".filters-panel");
    if (filtersPanel && !filtersPanel.contains(event.target) && event.target !== filtersBtn) {
      filtersPanel.remove();
    }
  });

  // Inicializar vista y búsqueda si hay valor prellenado
  toggleViewMode("grid");
  if (searchInput && searchInput.value.trim() !== "") {
    searchProjects();
  }
});
