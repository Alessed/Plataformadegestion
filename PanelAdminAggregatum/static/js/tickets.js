document.addEventListener('DOMContentLoaded', function() {
    // Manejo de filtros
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
                        <label><input type="checkbox" name="status" value="open"> Open</label>
                        <label><input type="checkbox" name="status" value="assigned"> Assigned</label>
                        <label><input type="checkbox" name="status" value="waiting"> Waiting for Customer</label>
                        <label><input type="checkbox" name="status" value="resolved"> Resolved</label>
                        <label><input type="checkbox" name="status" value="closed"> Closed</label>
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
                const ticketItems = document.querySelectorAll('.ticket-item');
                ticketItems.forEach(item => {
                    const itemStatus = item.querySelector('.ticket-status').classList[1] || '';
                    const itemPriority = item.querySelector('.ticket-priority').classList[1] || '';
                    
                    const statusMatch = selectedStatus.length === 0 || selectedStatus.includes(itemStatus);
                    const priorityMatch = selectedPriority.length === 0 || selectedPriority.includes(itemPriority);
                    
                    item.style.display = (statusMatch && priorityMatch) ? 'flex' : 'none';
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
                const ticketItems = document.querySelectorAll('.ticket-item');
                ticketItems.forEach(item => {
                    item.style.display = 'flex';
                });
                
                filtersPanel.style.display = 'none';
            });
        }
    }

    // Manejo de búsqueda
    const searchInput = document.querySelector('.search-input');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            const searchTerm = this.value.toLowerCase();
            const ticketItems = document.querySelectorAll('.ticket-item');
            
            ticketItems.forEach(item => {
                const title = item.querySelector('h4').textContent.toLowerCase();
                const description = item.querySelector('.ticket-excerpt').textContent.toLowerCase();
                
                if (title.includes(searchTerm) || description.includes(searchTerm)) {
                    item.style.display = 'flex';
                } else {
                    item.style.display = 'none';
                }
            });
        });
    }

    // Función para cargar los detalles de un ticket mediante AJAX
    function loadTicketDetails(ticketId) {
        // Mostrar algún indicador de carga si lo deseas
        const ticketDetail = document.querySelector('.ticket-detail');
        if (ticketDetail) {
            ticketDetail.classList.add('loading');
        }
        
        // Construir la URL correctamente usando la base de URL
        const baseUrl = window.djangoUrls.ticketDetailsBase;
        const ticketUrl = `${baseUrl}${ticketId}/`;
        
        // Realizar petición AJAX
        fetch(ticketUrl)
            .then(response => {
                if (!response.ok) {
                    throw new Error(`Error: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                updateTicketDetailPanel(data);
            })
            .catch(error => {
                console.error('Error al cargar los detalles del ticket:', error);
            })
            .finally(() => {
                // Quitar indicador de carga
                if (ticketDetail) {
                    ticketDetail.classList.remove('loading');
                }
            });
    }

    // Función para actualizar el panel de detalles con los datos del ticket
    function updateTicketDetailPanel(ticket) {
        const idElement = document.querySelector('.ticket-detail');
        if (idElement) {
            idElement.setAttribute('data-ticket-id', ticket.id);
            console.log("TICKET: ", ticket.id)
        }
        // Actualizar título
        const titleElement = document.querySelector('.ticket-detail-header h3');
        if (titleElement) {
            titleElement.textContent = ticket.id + ' - ' + ticket.title;
        }
                
        // Actualizar información del proyecto
        const projectElement = document.querySelector('.info-row:nth-child(1) .info-value');
        if (projectElement) {
            projectElement.textContent = ticket.project;
        }
        
        // Actualizar tipo
        const typeElement = document.querySelector('.info-row:nth-child(2) .info-value');
        if (typeElement) {
            typeElement.textContent = ticket.type.charAt(0).toUpperCase() + ticket.type.slice(1);
        }
        
        // Actualizar estado
        const statusElement = document.querySelector('.info-row:nth-child(3) .info-value');
        if (statusElement) {
            // Limpiar clases anteriores
            statusElement.className = 'info-value status-badge';
            // Añadir la clase del status actual
            statusElement.classList.add(ticket.status);
            statusElement.textContent = ticket.status.toUpperCase();
        }
        
        // Actualizar prioridad
        const priorityElement = document.querySelector('.info-row:nth-child(4) .info-value');
        if (priorityElement) {
            // Limpiar clases anteriores
            priorityElement.className = 'info-value priority-badge';
            // Añadir la clase de la prioridad actual
            priorityElement.classList.add(ticket.priority);
            priorityElement.textContent = ticket.priority.toUpperCase();
        }
        
        // Actualizar creado por
        const createdByElement = document.querySelector('.info-row:nth-child(5) .info-value');
        if (createdByElement) {
            createdByElement.textContent = ticket.created_by.full_name;
        }
        
        // Actualizar última actualización
        const lastUpdatedElement = document.querySelector('.info-row:nth-child(6) .info-value');
        if (lastUpdatedElement) {
            lastUpdatedElement.textContent = ticket.last_updated;
        }
        
        // Actualizar fecha de creación
        const createdAtElement = document.querySelector('.info-row:nth-child(7) .info-value');
        if (createdAtElement) {
            createdAtElement.textContent = ticket.created_at;
        }
        
        // Actualizar fecha límite
        const deadlineElement = document.querySelector('.info-row:nth-child(8) .info-value');
        if (deadlineElement) {
            deadlineElement.textContent = ticket.end_datetime || 'Not defined';
        }
        
        // Actualizar descripción
        const descriptionElement = document.querySelector('.ticket-description');
        if (descriptionElement) {
            descriptionElement.textContent = ticket.description;
        }
        
        // Actualizar usuarios asignados
        const assignedUsersContainer = document.querySelector('.assigned-users-list');
        if (assignedUsersContainer) {
            // Limpiar contenido actual
            assignedUsersContainer.innerHTML = '';
            
            if (ticket.assigned_to && ticket.assigned_to.length > 0) {
                // Crear elementos para cada usuario asignado
                ticket.assigned_to.forEach(user => {
                    const userDiv = document.createElement('div');
                    userDiv.className = 'assigned-user';
                    
                    const avatarDiv = document.createElement('div');
                    avatarDiv.className = 'user-avatar';
                    avatarDiv.textContent = user.username.charAt(0).toUpperCase();
                    
                    const nameDiv = document.createElement('div');
                    nameDiv.className = 'user-name';
                    nameDiv.textContent = user.full_name;
                    
                    userDiv.appendChild(avatarDiv);
                    userDiv.appendChild(nameDiv);
                    assignedUsersContainer.appendChild(userDiv);
                });
            } else {
                // Mostrar mensaje si no hay usuarios asignados
                const noUsersElement = document.createElement('p');
                noUsersElement.textContent = 'No users assigned to this ticket.';
                assignedUsersContainer.appendChild(noUsersElement);
            }
        }
    }

    // Manejo de selección de tickets
    const ticketItems = document.querySelectorAll('.ticket-item');
    if (ticketItems.length > 0) {
        ticketItems.forEach(item => {
            item.addEventListener('click', function() {
                // Remover clase active de todos los items
                ticketItems.forEach(i => i.classList.remove('active'));
                
                // Agregar clase active al item seleccionado
                this.classList.add('active');
                
                // En versión móvil, mostrar el detalle
                const ticketDetail = document.querySelector('.ticket-detail');
                if (ticketDetail) {
                    ticketDetail.classList.add('active');
                }
                
                // Obtener el ID del ticket y cargar sus detalles mediante AJAX
                const ticketId = this.dataset.ticketId;
                loadTicketDetails(ticketId);
            });
        });
    }

    // Botón para agregar nuevo ticket
    const addTicketBtn = document.querySelector('.add-ticket-btn');
    if (addTicketBtn) {
        addTicketBtn.addEventListener('click', function() {
            // Redirigir a la página de creación de tickets o mostrar modal
            console.log('Crear nuevo ticket');
        });
    }

    // Botones de acción en el detalle del ticket
    const actionButtons = document.querySelectorAll('.ticket-action-btn');
    if (actionButtons.length > 0) {
        actionButtons.forEach(btn => {
            btn.addEventListener('click', function(e) {
                e.stopPropagation();
                const action = this.querySelector('i').className;
                const ticketDetail = document.querySelector('.ticket-detail');
                const ticketId = ticketDetail?.dataset?.ticketId;
                if (action.includes('bx-edit')) {
                    console.log('Editar ticket');
                    location.href = `/tickets/edit_ticket/${ticketId}/`;
                } else if (action.includes('bx-trash')) {
                    confirmDelete(ticketId);
                } else if (action.includes('bx-check-circle')) {
                    confirmClose(ticketId);
                    console.log('Marcar ticket como completado');
                }
            });
        });
    }

    function confirmDelete(ticketId) {
    Swal.fire({
        title: "Delete ticket?",
        text: "This action cannot be undone.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        cancelButtonColor: "#3085d6",
        confirmButtonText: "Yes, delete it",
        cancelButtonText: "Cancel"
    }).then((result) => {

        if (result.isConfirmed) {
            // Ejecutar el DELETE real
            deleteTicket(ticketId);
        }
    });
}
function deleteTicket(ticketId) {
    
    fetch(`delete_ticket/${ticketId}/`, {
        method: "DELETE",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value,
        }
    })
    .then((response) => {
        if (!response.ok) throw new Error("Error deleting ticket");
        return response.json();
    })
    .then((data) => {

        Swal.fire({
            icon: "success",
            title: "Ticket deleted!",
            text: "The ticket was removed successfully.",
            timer: 1500,
            showConfirmButton: false
        });

        // Recarga la vista después del mensaje
        setTimeout(() => location.reload(), 1600);
    })
    .catch((err) => {
        console.error("Delete error:", err);

        Swal.fire({
            icon: "error",
            title: "Error",
            text: "Could not delete the ticket.",
        });
    });
}
function confirmClose(ticketId) {
    Swal.fire({
        title: "Close ticket?",
        text: "This action cannot be undone.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        cancelButtonColor: "#3085d6",
        confirmButtonText: "Yes, close it",
        cancelButtonText: "Cancel"
    }).then((result) => {

        if (result.isConfirmed) {
            // Ejecutar el close
            closeTicket(ticketId);
        }
    });
}
function closeTicket(ticketId) {
    
    fetch(`close_ticket/${ticketId}/`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value,
        }
    })
    .then((response) => {
        if (!response.ok) throw new Error("Error closing ticket");
        return response.json();
    })
    .then((data) => {

        Swal.fire({
            icon: "success",
            title: "Ticket closed!",
            text: "The ticket was closed successfully.",
            timer: 1500,
            showConfirmButton: false
        });

        // Recarga la vista después del mensaje
        setTimeout(() => location.reload(), 1600);
    })
    .catch((err) => {
        console.error("Delete error:", err);

        Swal.fire({
            icon: "error",
            title: "Error",
            text: "Could not close the ticket.",
        });
    });
}


}); 