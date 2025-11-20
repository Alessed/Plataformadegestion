document.addEventListener('DOMContentLoaded', function() {
  // Animación de elementos de timeline
  const timelineItems = document.querySelectorAll('.timeline-item');
  timelineItems.forEach((item, index) => {
    item.style.setProperty('--i', index);
  });

  // Alternar entre vistas
  const calendarViewBtn = document.querySelector('.calendar-view');
  const listViewBtn = document.querySelector('.list-view');
  const timelineContainer = document.querySelector('.timeline-container');

  if (calendarViewBtn && listViewBtn && timelineContainer) {
    // Definir estilos CSS para las diferentes vistas
    function setCalendarView() {
      timelineContainer.classList.remove('list-mode');
      timelineContainer.classList.add('calendar-mode');
      
      // Estilos específicos para vista calendario
      document.documentElement.style.setProperty('--timeline-layout', 'grid');
      document.documentElement.style.setProperty('--timeline-columns', 'repeat(auto-fill, minmax(300px, 1fr))');
      document.documentElement.style.setProperty('--timeline-item-width', '100%');
    }
    
    function setListView() {
      timelineContainer.classList.remove('calendar-mode');
      timelineContainer.classList.add('list-mode');
      
      // Estilos específicos para vista lista
      document.documentElement.style.setProperty('--timeline-layout', 'block');
      document.documentElement.style.setProperty('--timeline-columns', 'none');
      document.documentElement.style.setProperty('--timeline-item-width', '100%');
    }
    
    calendarViewBtn.addEventListener('click', function() {
      calendarViewBtn.classList.add('active');
      listViewBtn.classList.remove('active');
      setCalendarView();
    });

    listViewBtn.addEventListener('click', function() {
      listViewBtn.classList.add('active');
      calendarViewBtn.classList.remove('active');
      setListView();
    });
    
    // Inicializar la vista activa
    if (calendarViewBtn.classList.contains('active')) {
      setCalendarView();
    } else if (listViewBtn.classList.contains('active')) {
      setListView();
    }
  }

  // Implementación del botón de filtros
  const filtersBtn = document.querySelector('.filters-btn');
  
  if (filtersBtn) {
    // Crear el panel de filtros dinámicamente si no existe
    let filtersPanel = document.querySelector('.filters-panel');
    
    if (!filtersPanel) {
      filtersPanel = document.createElement('div');
      filtersPanel.className = 'filters-panel';
      filtersPanel.innerHTML = `
        <div class="filter-group">
          <h4>Status</h4>
          <div class="filter-options">
          <label><input type="checkbox" name="status" value="not-started"> Not Started</label>
            <label><input type="checkbox" name="status" value="in-progress"> In Progress</label>
            <label><input type="checkbox" name="status" value="testing"> Testing</label>
            <label><input type="checkbox" name="status" value="completed"> Completed</label>
          </div>
        </div>
        <div class="filter-group">
          <h4>Priority</h4>
          <div class="filter-options">
            <label><input type="checkbox" name="priority" value="low"> Low</label>
            <label><input type="checkbox" name="priority" value="medium"> Medium</label>
            <label><input type="checkbox" name="priority" value="high"> High</label>
            <label><input type="checkbox" name="priority" value="urgent"> Urgent</label>
          </div>
        </div>
        <div class="filter-actions">
          <button class="apply-filters-btn">Apply</button>
          <button class="reset-filters-btn">Reset</button>
        </div>
      `;
      
      // Añadir el panel después del botón de filtros
      const filterOptions = document.querySelector('.filter-options');
      filterOptions.appendChild(filtersPanel);
      
      // Inicialmente oculto
      filtersPanel.style.display = 'none';
    }
    
    // Toggle para mostrar/ocultar el panel de filtros
    filtersBtn.addEventListener('click', function(e) {
      e.stopPropagation();
      if (filtersPanel.style.display === 'none') {
        filtersPanel.style.display = 'block';
      } else {
        filtersPanel.style.display = 'none';
      }
    });
    
    // Cerrar el panel cuando se hace clic fuera de él
    document.addEventListener('click', function(e) {
      if (filtersPanel && filtersPanel.style.display === 'block') {
        if (!filtersPanel.contains(e.target) && e.target !== filtersBtn) {
          filtersPanel.style.display = 'none';
        }
      }
    });
    
    // Evitar que se cierre al hacer clic dentro del panel
    filtersPanel.addEventListener('click', function(e) {
      e.stopPropagation();
    });
    
    // Funcionalidad para los botones dentro del panel
    const applyFiltersBtn = filtersPanel.querySelector('.apply-filters-btn');
    const resetFiltersBtn = filtersPanel.querySelector('.reset-filters-btn');
    
    if (applyFiltersBtn) {
      applyFiltersBtn.addEventListener('click', function() {
        // Lógica para aplicar filtros
        const selectedStatus = Array.from(filtersPanel.querySelectorAll('input[name="status"]:checked'))
          .map(checkbox => checkbox.value);
        
        const selectedPriority = Array.from(filtersPanel.querySelectorAll('input[name="priority"]:checked'))
          .map(checkbox => checkbox.value);
        
        // Filtrar elementos
        timelineItems.forEach(item => {
          const taskStatusEl = item.querySelector('.task-status');
          let itemStatus = taskStatusEl?.dataset.status?.toLowerCase() || taskStatusEl?.textContent.trim().toLowerCase() || '';
          
          // Convertir espacios a guiones para que coincida con los valores del filtro
          itemStatus = itemStatus.replace(/\s+/g, '-');
          
          const itemPriority = Array.from(item.classList)
            .find(cls => cls.startsWith('priority-'))?.replace('priority-', '') || '';
          
          const statusMatch = selectedStatus.length === 0 || selectedStatus.includes(itemStatus);
          const priorityMatch = selectedPriority.length === 0 || selectedPriority.includes(itemPriority);
          
          item.style.display = (statusMatch && priorityMatch) ? 'block' : 'none';
        });
        
        filtersPanel.style.display = 'none';
      });
    }
    
    if (resetFiltersBtn) {
      resetFiltersBtn.addEventListener('click', function() {
        // Desmarcar todas las casillas
        filtersPanel.querySelectorAll('input[type="checkbox"]').forEach(checkbox => {
          checkbox.checked = false;
        });
        
        // Mostrar todos los elementos
        timelineItems.forEach(item => {
          item.style.display = 'block';
        });
        
        filtersPanel.style.display = 'none';
      });
    }
  }


  // Implementación de la búsqueda
  const searchInput = document.querySelector('.search-input');
  
  if (searchInput) {
    searchInput.addEventListener('input', function() {
      const searchTerm = this.value.toLowerCase();
      
      // Si no hay término de búsqueda, mostramos todas las tareas
      if (!searchTerm) {
        timelineItems.forEach(item => {
          item.style.display = 'block';
        });
        return;
      }
      
      // Filtramos las tareas según el término de búsqueda
      timelineItems.forEach(item => {
        const taskTitle = item.querySelector('.task-header h4').textContent.toLowerCase();
        const taskDesc = item.querySelector('.task-details p')?.textContent.toLowerCase() || '';
        const projectName = item.querySelector('.meta-item:nth-child(3) span')?.textContent.toLowerCase() || '';
        
        if (taskTitle.includes(searchTerm) || 
            taskDesc.includes(searchTerm) || 
            projectName.includes(searchTerm)) {
          item.style.display = 'block';
        } else {
          item.style.display = 'none';
        }
      });
    });
  }
});