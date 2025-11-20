document.addEventListener('DOMContentLoaded', function() {
    const body = document.querySelector('body'),
        sidebar = document.querySelector('.sidebar'),
        toggle = document.querySelector('.toggle'),
        searchBtn = document.querySelector('.search-box'),
        modeSwitch = document.querySelector('.toggle-switch'),
        modeText = document.querySelector('.mode-text');
        
        
    const sidebarImage = document.getElementById('sidebarImage');
    
    // Crear elementos para la versión móvil
    createMobileElements();
    
    // Función para crear elementos responsivos
    function createMobileElements() {
        // Crear botón hamburguesa
        const mobileToggle = document.createElement('div');
        mobileToggle.className = 'mobile-toggle';
        mobileToggle.innerHTML = '<i class="bx bx-menu"></i>';
        document.body.appendChild(mobileToggle);
        
        // Crear overlay
        const overlay = document.createElement('div');
        overlay.className = 'sidebar-overlay';
        document.body.appendChild(overlay);
        
        // Event listener para botón móvil
        mobileToggle.addEventListener('click', () => {
            sidebar.classList.toggle('show');
            overlay.classList.toggle('active');
            
            // Cambiar icono del botón
            if (sidebar.classList.contains('show')) {
                mobileToggle.innerHTML = '<i class="bx bx-x"></i>';
            } else {
                mobileToggle.innerHTML = '<i class="bx bx-menu"></i>';
            }
        });
        
        // Cerrar al hacer clic en el overlay
        overlay.addEventListener('click', () => {
            sidebar.classList.remove('show');
            overlay.classList.remove('active');
            mobileToggle.innerHTML = '<i class="bx bx-menu"></i>';
        });
    }
    
    // Función para verificar ancho de pantalla y ajustar comportamiento
    function checkScreenWidth() {
        if (window.innerWidth <= 991) {
            // Solo agregar close si no está en estado "show"
            if (!sidebar.classList.contains('show')) {
                sidebar.classList.add('close');
            }
        }
    }
    
    // Ejecutar al cargar la página
    checkScreenWidth();
    
    // Ejecutar cuando cambie el tamaño de la ventana
    window.addEventListener('resize', checkScreenWidth);
    
    // Sidebar toggle (versión desktop)
    toggle.addEventListener('click', () => {
        sidebar.classList.toggle("close");

        // Obtener rutas desde los atributos logo-
        const originalImagePath = sidebarImage.getAttribute('logo-original');
        const contractedImagePath = sidebarImage.getAttribute('logo-contracted');

        // Cambiar la imagen dependiendo del estado de la sidebar
        sidebarImage.src = sidebar.classList.contains("close") ? contractedImagePath : originalImagePath;
    });

    // Abrir sidebar al buscar
    searchBtn.addEventListener('click', () => {
        if (window.innerWidth <= 991) {
            sidebar.classList.add("show");
            document.querySelector('.sidebar-overlay').classList.add('active');
        } else {
            sidebar.classList.remove("close");
        }
    });

    // Filtro de búsqueda en el menú
    const searchInput = document.getElementById("searchInput");
    const menuItems = document.querySelectorAll(".menu-links .nav-link");

    searchInput.addEventListener("input", function () {
        const searchTerm = searchInput.value.toLowerCase();

        menuItems.forEach(item => {
            const text = item.innerText.toLowerCase();
            item.style.display = text.includes(searchTerm) ? "" : "none";
        });
    });

    // Dropdown de usuario mejorado
    const userDropdown = document.querySelector(".user-dropdown");
    const sublista = document.querySelector(".sublista");

    // Asegurarse de que la sublista esté oculta inicialmente
    if (sublista) {
        sublista.style.display = 'none';
        
        // Manejar click en el dropdown de usuario
        userDropdown.addEventListener("click", function(event) {
            event.preventDefault();
            event.stopPropagation(); 
            sublista.classList.toggle("show");
            
            // Ajustar posición basada en el estado de la sidebar y tamaño de pantalla
            if (window.innerWidth <= 991) {
                // Versión móvil
                sublista.style.left = '170px';
                sublista.style.top = '-80px';
            } else {
                // Versión desktop
                const isSidebarClosed = sidebar.classList.contains('close');
                if (isSidebarClosed) {
                    sublista.style.left = '80px';
                    sublista.style.top = '-80px';
                } else {
                    sublista.style.left = '65px';
                    sublista.style.top = '-80px';
                }
            }
        });
        
        // Cerrar sublista cuando se hace clic fuera de ella
        document.addEventListener("click", function(event) {
            // Solo cerrar si no se ha hecho clic en el dropdown o dentro de la sublista
            if (!userDropdown.contains(event.target) && !sublista.contains(event.target)) {
                sublista.classList.remove("show");
            }
        });
        
        // Evitar que los clics dentro de la sublista la cierren
        sublista.addEventListener("click", function(event) {
            event.stopPropagation();
        });
    }
});

