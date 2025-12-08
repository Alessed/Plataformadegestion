document.addEventListener('DOMContentLoaded', function() {
    // Variables
    const addUserBtn = document.getElementById('addAssignedUserBtn');
    const assignedUsersList = document.getElementById('assignedUsersList');
    const assignedUserSelect = document.getElementById('assigned_user');
    const endDatetimeInput = document.getElementById('end_datetime');
    const addTicketForm = document.getElementById('addTicketForm');
    const projectSelect = document.getElementById('project');
    console.log("assignedUsersList ",assignedUsersList)
    // Función para añadir usuarios asignados a la lista
    addUserBtn.addEventListener('click', function() {
        const selectedOption = assignedUserSelect.options[assignedUserSelect.selectedIndex];
        
        if (selectedOption && selectedOption.value) {
            // Verificar si el usuario ya está en la lista
            const existingUser = document.querySelector(`[data-user-id="${selectedOption.value}"]`);
            if (existingUser) return;
            
            // Crear etiqueta de usuario
            const userTag = document.createElement('div');
            userTag.className = 'user-tag';
            userTag.dataset.userId = selectedOption.value;
            
            // Crear input oculto para enviar el valor
            const hiddenInput = document.createElement('input');
            hiddenInput.type = 'hidden';
            hiddenInput.name = 'assigned_to';
            hiddenInput.value = selectedOption.value;
            
            // Añadir nombre e icono para eliminar
            userTag.innerHTML = `
                ${selectedOption.text}
                <i class='bx bx-x' data-user-id="${selectedOption.value}"></i>
            `;
            
            userTag.appendChild(hiddenInput);
            assignedUsersList.appendChild(userTag);
            
            // Deseleccionar la opción
            assignedUserSelect.selectedIndex = 0;
        }
    });
    
    // Eliminar usuarios asignados de la lista
    assignedUsersList.addEventListener('click', function(e) {
        if (e.target.tagName === 'I' && e.target.classList.contains('bx-x')) {
            const userId = e.target.dataset.userId;
            const userTag = document.querySelector(`.user-tag[data-user-id="${userId}"]`);
            
            if (userTag) {
                userTag.remove();
            }
        }
    });
    
    // Cargar usuarios del proyecto seleccionado
    if (projectSelect) {
        projectSelect.addEventListener('change', function() {
            const projectId = this.value;
            if (projectId) {
                getUsers(projectId);
            }
        });
    }
    
    // Enviar formulario
    if (addTicketForm) {
        addTicketForm.addEventListener('submit', async function(e) {
            e.preventDefault(); 
            
            const formData = new FormData(addTicketForm);
            console.log(formData.assignedUsersList)
            
            try {
                const response = await fetch('/tickets/create_ticket/', {
                    method: 'POST',
                    body: formData,
                    headers: {
                        'X-CSRFToken': formData.get('csrfmiddlewaretoken')
                    }
                });
        
                if (!response.ok) {
                    if(response.status === 400){
                        const data = await response.json();
                        await Swal.fire({
                            title: "Something went wrong!",
                            text: data.message,
                            icon: "error",
                        });
                        return;
                    }
                    else{
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }
                }
        
                await Swal.fire({
                    title: "Ticket created!",
                    text: "Everything went well, the ticket was created!",
                    icon: "success",
                });
                window.location.href = '/tickets/';
                    
            } catch(error) {
                console.error('Error:', error);
                Swal.fire({
                    title: "Connection error",
                    text: "Please try again later",
                    icon: "error",
                });
            }
        });
    }
});

async function getUsers(projectId) {
    if (!projectId) return;
    try {
        // Realizar la petición al backend
        const response = await fetch(`/tickets/get-users-by-team/?project_id=${projectId}`);
        const data = await response.json();
        
        // Obtener el select de usuarios
        const assignedUserSelect = document.getElementById('assigned_user');
        
        // Limpiar las opciones actuales (excepto la primera)
        while (assignedUserSelect.options.length > 1) {
            assignedUserSelect.remove(1);
        }
        
        // Añadir las nuevas opciones
        data.users.forEach(user => {
            const option = document.createElement('option');
            option.value = user.id;
            option.textContent = `${user.first_name} ${user.last_name}`;
            assignedUserSelect.appendChild(option);
        });
    } catch (error) {
        console.error('Error al obtener usuarios del proyecto:', error);
    }
}