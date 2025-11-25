document.getElementById("user-search").addEventListener("input", function () {
    const search = this.value.toLowerCase();
    document.querySelectorAll(".user-item").forEach(item => {
        item.style.display = item.textContent.toLowerCase().includes(search) ? "" : "none";
    });
});

document.addEventListener('DOMContentLoaded', function() {
    // Variables
    const addTeamForm = document.getElementById('addTeamForm');

    
    // Enviar formulario
    if (addTeamForm) {
        addTeamForm.addEventListener('submit', async function(e) {
            e.preventDefault(); 
            
            formData = new FormData(addTeamForm);
            
            try {
                const response = await fetch('/teams/create_team/', {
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
                    title: "Team created!",
                    text: "Everything went well, the team was created!",
                    icon: "success",
                });
                window.location.href = '/teams/';
                    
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
    
    // Función para validar email
    function isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }
});