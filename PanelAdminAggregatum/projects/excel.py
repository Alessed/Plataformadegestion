# excel.py
import os
from django.conf import settings
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image
from django.utils import timezone
from io import BytesIO

def export_project_tasks_to_excel(project):
    wb = Workbook()
    
    # --- PALETA DE COLORES ---
    COLOR_HEADER_BG = "343A40"     # Gris oscuro para cabecera
    COLOR_HEADER_TXT = "FFFFFF"    # Texto blanco
    COLOR_BRAND_GREEN = "8DBC29"   # Tu verde característico
    COLOR_ZEBRA_EVEN = "FFFFFF"    # Blanco
    COLOR_ZEBRA_ODD = "E9ECEF"     # Gris más oscuro/visible para la cebra

    # Colores pastel rotativos para agrupar las Tareas Padre en la Hoja 2
    PARENT_COLORS = [
        "D4EDDA",  # Verde pastel
        "CCE5FF",  # Azul pastel
        "FFF3CD",  # Amarillo pastel
        "F8D7DA",  # Rojo/Rosa pastel
        "E2E3E5"   # Gris pastel
    ]

    # --- FUNCIÓN DE DISEÑO DE CABECERA (Aplica para ambas hojas) ---
    def setup_sheet_header(ws, report_title, headers, end_col_letter):
        # 1. Espacio para el Logo (Combinamos A y B en las 3 primeras filas)
        ws.merge_cells('A1:B3')
        
        # 2. Espacio para el Título (A partir de la C)
        ws.merge_cells(f'C1:{end_col_letter}3')
        title_cell = ws['C1']
        title_cell.value = report_title
        title_cell.font = Font(size=18, bold=True, color="343A40")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # 3. Insertar Logo con mayor tamaño
        try:
            # Ruta para imagen
            logo_path = os.path.join(settings.BASE_DIR, 'static', 'img', 'logo.png')
            if os.path.exists(logo_path):
                img = Image(logo_path)
                # Aumentamos el tamaño para aprovechar las dos columnas
                img.height = 70 
                img.width = 240
                ws.add_image(img, 'A1')
            else:
                ws['A1'] = "LOGO"
                ws['A1'].font = Font(size=14, bold=True, color=COLOR_BRAND_GREEN)
                ws['A1'].alignment = Alignment(vertical="center", horizontal="center")
        except Exception:
            pass 
        
        # 4. Diseño de los Encabezados de la Tabla (Fila 4)
        fill_header = PatternFill(start_color=COLOR_HEADER_BG, end_color=COLOR_HEADER_BG, fill_type="solid")
        font_header = Font(color=COLOR_HEADER_TXT, bold=True)
        border_bottom = Border(bottom=Side(style='thick', color=COLOR_BRAND_GREEN))
        
        for col_num, header_title in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_num, value=header_title)
            cell.fill = fill_header
            cell.font = font_header
            cell.border = border_bottom
            cell.alignment = Alignment(horizontal="center", vertical="center")
            ws.column_dimensions[cell.column_letter].width = 25

    # --- INICIALIZAR HOJA 1: RESUMEN ---
    ws1 = wb.active
    ws1.title = "Resumen de Tareas"
    headers_hoja1 = [
        'Requerimiento', 'Propietario', 'Cliente', 'Estado', 'Tiempo invertido (HH)', 
        'Fecha de inicio', 'Fecha de finalización', 'Tiempo cotizado (Linktech)', 
        'Actividad / Descripción', 'Comentarios de Ajuste'
    ]
    setup_sheet_header(ws1, f"Reporte de Actividades: {project.name}", headers_hoja1, "J")

    # --- INICIALIZAR HOJA 2: SUBTAREAS ---
    ws2 = wb.create_sheet(title="Detalle de Subtareas")
    headers_hoja2 = [
        'Requerimiento (Tarea Padre)', 'Subtarea', 'Descripción', 
        'Tiempo Invertido', 'Estado'
    ]
    setup_sheet_header(ws2, f"Desglose de Subtareas: {project.name}", headers_hoja2, "E")

    # --- EXTRACCIÓN Y LLENADO DE DATOS ---
    tasks = project.task_set.all().select_related(
        'status', 'customer'
    ).prefetch_related('assigned_to', 'subtasks')

    for task in tasks:
        # HOJA 1: Llenado de Tareas
        owners = ", ".join([user.get_full_name() or user.username for user in task.assigned_to.all()])
        customer_name = task.customer.name if task.customer else project.customer.name
        
        if task.start_date:
            dt_start = timezone.localtime(task.start_date) if timezone.is_aware(task.start_date) else task.start_date
            start_date_str = dt_start.strftime('%Y-%m-%d %H:%M')
        else:
            start_date_str = ""
            
        end_date_str = task.end_date.strftime('%Y-%m-%d') if task.end_date else "Pendiente"
        
        real_hours = task.real_hours.total_seconds() / 3600 if task.real_hours else 0 
        estimated_hours = task.estimated_hours.total_seconds() / 3600 if task.estimated_hours else 0
        
        ws1.append([
            task.title, owners, customer_name, task.status.status, 
            round(real_hours, 2), start_date_str, end_date_str, 
            round(estimated_hours, 2), task.description, 
            getattr(task, 'adjustment_comments', '')
        ])
        
        # HOJA 2: Llenado de Subtareas
        for subtask in task.subtasks.all():
            sub_real_hours = subtask.real_hours.total_seconds() / 3600 if subtask.real_hours else 0
            ws2.append([
                task.title, subtask.title, subtask.description, 
                round(sub_real_hours, 2), "Completada" if subtask.is_completed else "Pendiente"
            ])

    # --- DISEÑO FINAL: CEBREADO, BORDES Y COLORES ROTATIVOS ---
    ALTO_FILA_ESTANDAR = 18 
    thin_border = Border(
        left=Side(style='thin', color='CCCCCC'), right=Side(style='thin', color='CCCCCC'),
        top=Side(style='thin', color='CCCCCC'), bottom=Side(style='thin', color='CCCCCC')
    )

    # 1. Aplicar diseño a Hoja 1
    for row_idx, row in enumerate(ws1.iter_rows(min_row=5, max_col=10, max_row=ws1.max_row), start=5):
        ws1.row_dimensions[row_idx].height = ALTO_FILA_ESTANDAR
        fill_color = COLOR_ZEBRA_EVEN if row_idx % 2 == 0 else COLOR_ZEBRA_ODD
        row_fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        
        for cell in row:
            cell.fill = row_fill
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top", horizontal="center")
            
        # Textos largos alineados a la izquierda y con wrap text
        row[8].alignment = Alignment(wrap_text=True, vertical="top", horizontal="left") 
        row[9].alignment = Alignment(wrap_text=True, vertical="top", horizontal="left") 

    # 2. Aplicar diseño a Hoja 2 (Con bloques de colores dinámicos)
    current_parent = None
    color_idx = -1
    font_dark = Font(bold=True, color="212529") # Texto oscuro para contraste

    for row_idx, row in enumerate(ws2.iter_rows(min_row=5, max_col=5, max_row=ws2.max_row), start=5):
        ws2.row_dimensions[row_idx].height = ALTO_FILA_ESTANDAR
        
        # Control de color zebra base
        fill_color = COLOR_ZEBRA_EVEN if row_idx % 2 == 0 else COLOR_ZEBRA_ODD
        row_fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        
        # Lógica para cambiar de color al detectar una nueva Tarea Padre
        parent_task_val = row[0].value
        if parent_task_val != current_parent:
            current_parent = parent_task_val
            color_idx = (color_idx + 1) % len(PARENT_COLORS)
            
        parent_fill = PatternFill(start_color=PARENT_COLORS[color_idx], end_color=PARENT_COLORS[color_idx], fill_type="solid")

        for col_idx, cell in enumerate(row):
            cell.border = thin_border
            if col_idx == 0:
                # La primera columna recibe el color del bloque
                cell.fill = parent_fill
                cell.font = font_dark
                cell.alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)
            else:
                # El resto conserva la cebra
                cell.fill = row_fill
                cell.alignment = Alignment(vertical="top", horizontal="center")
                
        row[2].alignment = Alignment(wrap_text=True, vertical="top", horizontal="left") # Descripción Subtarea

    # Congelar panel desde la fila 5
    ws1.freeze_panes = 'A5'
    ws2.freeze_panes = 'A5'

    # Guardar en memoria
    virtual_workbook = BytesIO()
    wb.save(virtual_workbook)
    virtual_workbook.seek(0)
    
    return virtual_workbook