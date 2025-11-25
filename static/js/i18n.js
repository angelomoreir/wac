/**
 * QCS - QuantumCare Suite - Internationalization
 */
const i18n = {
  pt: {
    // Nav & Pages
    'nav.dashboard':'Painel','nav.cleaner':'Limpeza','nav.advanced_cleaner':'Limpeza Avançada','nav.startup':'Arranque','nav.services':'Serviços',
    'nav.registry':'Registo','nav.quickfix':'Reparação','nav.scheduler':'Agendador','nav.optimization':'Otimização','nav.hardware':'Hardware','nav.logs':'Registos',
    // Advanced Cleaner
    'duplicates':'Duplicados','large_files':'Ficheiros Grandes','windows_logs':'Logs Windows','uninstaller':'Desinstalador',
    'find_duplicates':'Encontrar Duplicados','find_large':'Ficheiros Grandes','clean_logs':'Limpar Logs',
    'scanning':'A analisar...','scanning_duplicates':'A analisar duplicados...',
    'duplicate_groups':'grupos de duplicados','no_duplicates':'Sem duplicados encontrados',
    'no_large_files':'Sem ficheiros grandes','no_old_logs':'Sem logs antigos',
    'deleted':'Eliminados','freed':'libertados','select_files':'Selecione ficheiros','confirm_delete_files':'Eliminar {count} ficheiros?',
    'path_copied':'Caminho copiado','confirm_clean_logs':'Limpar todos os logs?','search_programs':'Pesquisar programas...',
    'uninstall':'Desinstalar','residue':'Resíduos','no_programs':'Sem programas','and':'e','more':'mais','days':'dias',
    // Dashboard
    'cpu_usage':'Utilização CPU','memory_usage':'Utilização Memória','disk_usage':'Utilização Disco','free':'livre',
    'system_uptime':'Tempo de Atividade','resource_history':'Histórico de Recursos','disk_space':'Espaço em Disco',
    'system_info':'Informação do Sistema','top_processes':'Processos Principais','quick_actions':'Ações Rápidas',
    'computer':'Computador','os':'Sistema','architecture':'Arquitetura','processor':'Processador','user':'Utilizador',
    'process':'Processo','action':'Ação','clean_system':'Limpar Sistema','startup_apps':'Apps Arranque',
    'services':'Serviços','flush_dns':'Limpar DNS','quick_fix':'Reparação','restore_point':'Ponto Restauro','boot':'Arranque',
    // Cleaner
    'temp_files':'Ficheiros Temporários','browser_cache':'Cache do Browser','recycle_bin':'Reciclagem',
    'total_space':'Espaço Total','scan_all':'Analisar Tudo','clean_all':'Limpar Tudo','files':'ficheiros',
    'scan':'Analisar','clean':'Limpar','scanning':'A analisar...','cleaning':'A limpar...',
    'cleanup_history':'Histórico de Limpeza','no_history':'Sem histórico','type':'Tipo',
    'files_cleaned':'Ficheiros','space_freed':'Espaço Libertado',
    // Startup  
    'refresh':'Atualizar','backup':'Backup','startup_programs':'Programas de Arranque',
    'programs_desc':'Programas que iniciam com o Windows','status':'Estado','name':'Nome','path':'Caminho',
    'location':'Localização','actions':'Ações','total_programs':'Total de programas',
    'backups':'Cópias de Segurança','no_backups':'Sem cópias','creating_backup':'A criar cópia...',
    'add_program':'Adicionar Programa','current_user':'Apenas utilizador atual',
    // Services
    'search_services':'Pesquisar serviços...','all_status':'Todos os Estados','running':'Em execução',
    'stopped':'Parado','critical_services':'Serviços Críticos','all_services':'Todos os Serviços',
    'total':'Total','display_name':'Nome de Exibição','startup_type':'Arranque',
    'starting':'A iniciar','stopping':'A parar','restarting':'A reiniciar',
    'start':'Iniciar','stop':'Parar','restart':'Reiniciar',
    // Registry
    'caution':'Cuidado','registry_warning':'Modificar o Registo pode causar instabilidade. Crie sempre uma cópia.',
    'backup_registry':'Criar Cópia do Registo','scan_registry':'Analisar Registo','restore_registry':'Restaurar',
    'create_backup':'Criar Cópia','scan_now':'Analisar Agora','restore_backup':'Restaurar Cópia',
    'scan_results':'Resultados da Análise','clean_selected':'Limpar Selecionados',
    'registry_backups':'Cópias do Registo','no_issues':'Sem problemas! O registo está limpo.',
    'issues_found':'problemas encontrados','creating':'A criar...','scanning_registry':'A analisar...',
    // QuickFix
    'network_repairs':'Reparações de Rede','flush_dns_desc':'Limpar cache DNS','reset_network':'Reiniciar Rede',
    'reset_network_desc':'Reiniciar Winsock e IP','restart_services':'Reiniciar Serviços',
    'restart_services_desc':'Reiniciar serviços de rede','clear_wu_cache':'Limpar Cache WU',
    'clear_wu_desc':'Cache do Windows Update','system_repairs':'Reparações do Sistema',
    'sfc_scan':'Análise SFC','sfc_desc':'Verificador de Ficheiros','run_scan':'Executar','dism_repair':'Reparação DISM',
    'dism_desc':'Serviço de Imagem','run_repair':'Reparar','system_restore':'Restauro do Sistema',
    'create_restore':'Criar Ponto de Restauro','quick_actions_title':'Ações Rápidas',
    'clear_icon_cache':'Limpar Cache Ícones','clear_icon_desc':'Corrigir ícones em falta',
    'check_disk':'Verificar Disco','check_disk_desc':'Verificar erros disco C:','output_log':'Registo de Saída','ready':'Pronto...',
    // Scheduler
    'create_task':'Criar Tarefa Agendada','task_name':'Nome da Tarefa','schedule':'Agendamento',
    'daily':'Diário (3:00)','weekly':'Semanal (Segunda)','monthly':'Mensal (Dia 1)',
    'cleanup_types':'Tipos de Limpeza','temp':'Temporários','browser':'Browser','recycle':'Reciclagem',
    'scheduled_tasks':'Tarefas Agendadas','next_run':'Próxima Execução','last_run':'Última Execução',
    'run':'Executar','delete':'Eliminar','no_tasks':'Sem tarefas agendadas',
    'about_tasks':'Sobre Tarefas Agendadas','about_desc':'Tarefas executam mesmo com a app fechada. Prefixo "QCS_" são desta app.',
    // Logs
    'all_categories':'Todas as Categorias','all_levels':'Todos os Níveis','info':'Info','warning':'Aviso','error':'Erro',
    'activity_logs':'Registos de Atividade','showing':'A mostrar','entries':'entradas',
    'time':'Hora','level':'Nível','category':'Categoria','details':'Detalhes','no_logs':'Sem registos',
    // Common
    'save':'Guardar','cancel':'Cancelar','confirm':'Confirmar','add':'Adicionar','loading':'A carregar...',
    'success':'Sucesso','yes':'Sim','no':'Não','size':'Tamanho','date':'Data',
    'connected':'Ligado','disconnected':'Desligado','dark_mode':'Modo Escuro','light_mode':'Modo Claro',
    // Messages
    'confirm_delete':'Tem a certeza que deseja eliminar?','confirm_clean':'Tem a certeza que deseja limpar?',
    'operation_success':'Operação concluída','operation_failed':'Operação falhou','processing':'A processar...',
    'no_data':'Sem dados','kill_process':'Terminar processo','process_terminated':'Processo terminado',
    'flushing_dns':'A limpar DNS...','creating_restore':'A criar ponto de restauro...',
    'select_one':'Selecione pelo menos um tipo','task_created':'Tarefa criada','failed_load':'Falha ao carregar',
    // Extra keys
    'click_scan':'Clique "Analisar" para ver ficheiros','last_cleaned':'Última Limpeza',
    'backup_desc':'Crie uma cópia do registo antes de alterações.','scan_desc':'Procurar entradas inválidas no registo.',
    'restore_desc':'Restaurar registo a partir de cópia.','sfc_desc':'Verificador de Ficheiros do Sistema',
    'dism_desc':'Serviço de Imagem - repara imagem Windows','run_scan':'Executar','run_repair':'Reparar',
    'system_restore':'Restauro do Sistema','clear_icon_cache':'Limpar Cache de Ícones','clear_icon_desc':'Corrigir ícones em falta',
    'check_disk':'Verificar Disco','check_disk_desc':'Analisar disco por erros','output_log':'Registo de Saída',
    'ready':'Pronto...','all_categories':'Todas as Categorias','all_levels':'Todos os Níveis',
    'activity_logs':'Registos de Atividade','showing':'A mostrar','entries':'entradas',
    'time':'Hora','category':'Categoria','details':'Detalhes','no_logs':'Sem registos encontrados',
    // Hardware
    'temperatures':'Temperaturas','temps_note':'Monitorização de temperatura pode requerer Open Hardware Monitor.',
    'power_plans':'Planos de Energia','power_settings':'Definições de Energia','hibernate':'Hibernação',
    'hibernate_desc':'Guardar estado no disco ao desligar','hardware_info':'Informação de Hardware',
    'motherboard':'Placa-mãe','memory':'Memória','graphics':'Gráficos (GPU)','storage':'Armazenamento',
    'disks':'Discos','cores':'núcleos','threads':'threads','slots':'slots',
    'benchmark':'Benchmark do Sistema','run_benchmark':'Executar Benchmark','benchmark_running':'A executar benchmark...',
    'benchmark_complete':'Benchmark concluído','points':'pontos','rating':'Classificação','overall':'Total',
    'disk':'Disco','running':'A executar...',
    // Optimization
    'disk_optimization':'Otimização de Disco','virtual_memory':'Memória Virtual','current_pagefile':'Pagefile Atual',
    'recommended':'Recomendado','initial_size':'Tamanho Inicial','max_size':'Tamanho Máximo','apply':'Aplicar',
    'performance_tweaks':'Tweaks de Performance','clear_memory':'Limpar Memória','clear_memory_desc':'Liberta memória em standby',
    'disk_cleanup':'Limpeza de Disco','disk_cleanup_desc':'Abrir ferramenta Windows',
    'tip_ssd':'SSDs não precisam de desfragmentação, apenas TRIM','tip_pagefile':'Pagefile recomendado: 1.5x a 3x a RAM',
    'tip_visual':'Desativar efeitos visuais melhora performance','tips':'Dicas','health':'Saúde',
    'analyze':'Analisar','defrag':'Desfragmentar','analyzing':'A analisar','fragmented':'fragmentado',
    'confirm_defrag':'Desfragmentar disco','defrag_started':'Desfragmentação iniciada','invalid_values':'Valores inválidos',
    'confirm_pagefile':'Alterar pagefile? Requer reinício.','restart_required':'Reinício necessário','clearing_memory':'A limpar memória...',
    'pf_auto_managed':'Pagefile é gerido automaticamente pelo Windows',
  },
  en: {
    // Nav & Pages
    'nav.dashboard':'Dashboard','nav.cleaner':'Cleaner','nav.advanced_cleaner':'Advanced Cleaner','nav.startup':'Startup','nav.services':'Services',
    'nav.registry':'Registry','nav.quickfix':'Quick Fix','nav.scheduler':'Scheduler','nav.optimization':'Optimization','nav.hardware':'Hardware','nav.logs':'Logs',
    // Advanced Cleaner
    'duplicates':'Duplicates','large_files':'Large Files','windows_logs':'Windows Logs','uninstaller':'Uninstaller',
    'find_duplicates':'Find Duplicates','find_large':'Large Files','clean_logs':'Clean Logs',
    'scanning':'Scanning...','scanning_duplicates':'Scanning for duplicates...',
    'duplicate_groups':'duplicate groups','no_duplicates':'No duplicates found',
    'no_large_files':'No large files found','no_old_logs':'No old logs found',
    'deleted':'Deleted','freed':'freed','select_files':'Select files','confirm_delete_files':'Delete {count} files?',
    'path_copied':'Path copied','confirm_clean_logs':'Clean all logs?','search_programs':'Search programs...',
    'uninstall':'Uninstall','residue':'Residue','no_programs':'No programs','and':'and','more':'more','days':'days',
    // Dashboard
    'cpu_usage':'CPU Usage','memory_usage':'Memory Usage','disk_usage':'Disk Usage','free':'free',
    'system_uptime':'System Uptime','resource_history':'Resource Usage History','disk_space':'Disk Space',
    'system_info':'System Information','top_processes':'Top Processes','quick_actions':'Quick Actions',
    'computer':'Computer','os':'OS','architecture':'Architecture','processor':'Processor','user':'User',
    'process':'Process','action':'Action','clean_system':'Clean System','startup_apps':'Startup Apps',
    'services':'Services','flush_dns':'Flush DNS','quick_fix':'Quick Fix','restore_point':'Restore Point','boot':'Boot',
    // Cleaner
    'temp_files':'Temporary Files','browser_cache':'Browser Cache','recycle_bin':'Recycle Bin',
    'total_space':'Total Space','scan_all':'Scan All','clean_all':'Clean All','files':'files',
    'scan':'Scan','clean':'Clean','scanning':'Scanning...','cleaning':'Cleaning...',
    'cleanup_history':'Cleanup History','no_history':'No history','type':'Type',
    'files_cleaned':'Files','space_freed':'Space Freed',
    // Startup
    'refresh':'Refresh','backup':'Backup','startup_programs':'Startup Programs',
    'programs_desc':'Programs that run when Windows starts','status':'Status','name':'Name','path':'Path',
    'location':'Location','actions':'Actions','total_programs':'Total programs',
    'backups':'Backups','no_backups':'No backups','creating_backup':'Creating backup...',
    'add_program':'Add Program','current_user':'Current user only',
    // Services
    'search_services':'Search services...','all_status':'All Status','running':'Running',
    'stopped':'Stopped','critical_services':'Critical Services','all_services':'All Services',
    'total':'Total','display_name':'Display Name','startup_type':'Startup',
    'starting':'Starting','stopping':'Stopping','restarting':'Restarting',
    'start':'Start','stop':'Stop','restart':'Restart',
    // Registry
    'caution':'Caution','registry_warning':'Modifying Registry can cause instability. Always create a backup.',
    'backup_registry':'Backup Registry','scan_registry':'Scan Registry','restore_registry':'Restore',
    'create_backup':'Create Backup','scan_now':'Scan Now','restore_backup':'Restore Backup',
    'scan_results':'Scan Results','clean_selected':'Clean Selected',
    'registry_backups':'Registry Backups','no_issues':'No issues found! Registry is clean.',
    'issues_found':'issues found','creating':'Creating...','scanning_registry':'Scanning...',
    // QuickFix
    'network_repairs':'Network Repairs','flush_dns_desc':'Clear DNS resolver cache','reset_network':'Reset Network',
    'reset_network_desc':'Reset Winsock & IP config','restart_services':'Restart Services',
    'restart_services_desc':'Restart network services','clear_wu_cache':'Clear WU Cache',
    'clear_wu_desc':'Windows Update cache','system_repairs':'System Repairs',
    'sfc_scan':'SFC Scan','sfc_desc':'System File Checker','run_scan':'Run Scan','dism_repair':'DISM Repair',
    'dism_desc':'Deployment Image Service','run_repair':'Run Repair','system_restore':'System Restore',
    'create_restore':'Create Restore Point','quick_actions_title':'Quick Actions',
    'clear_icon_cache':'Clear Icon Cache','clear_icon_desc':'Fix broken or missing icons',
    'check_disk':'Check Disk','check_disk_desc':'Scan C: drive for errors','output_log':'Output Log','ready':'Ready...',
    // Scheduler
    'create_task':'Create Scheduled Task','task_name':'Task Name','schedule':'Schedule',
    'daily':'Daily (3:00 AM)','weekly':'Weekly (Monday)','monthly':'Monthly (1st)',
    'cleanup_types':'Cleanup Types','temp':'Temp','browser':'Browser','recycle':'Recycle',
    'scheduled_tasks':'Scheduled Tasks','next_run':'Next Run','last_run':'Last Run',
    'run':'Run','delete':'Delete','no_tasks':'No scheduled tasks',
    'about_tasks':'About Scheduled Tasks','about_desc':'Tasks run even when app is closed. Prefix "QCS_" are managed by this app.',
    // Logs
    'all_categories':'All Categories','all_levels':'All Levels','info':'Info','warning':'Warning','error':'Error',
    'activity_logs':'Activity Logs','showing':'Showing','entries':'entries',
    'time':'Time','level':'Level','category':'Category','details':'Details','no_logs':'No logs found',
    // Common
    'save':'Save','cancel':'Cancel','confirm':'Confirm','add':'Add','loading':'Loading...',
    'success':'Success','yes':'Yes','no':'No','size':'Size','date':'Date',
    'connected':'Connected','disconnected':'Disconnected','dark_mode':'Dark Mode','light_mode':'Light Mode',
    // Messages
    'confirm_delete':'Are you sure you want to delete?','confirm_clean':'Are you sure you want to clean?',
    'operation_success':'Operation completed','operation_failed':'Operation failed','processing':'Processing...',
    'no_data':'No data','kill_process':'Kill process','process_terminated':'Process terminated',
    'flushing_dns':'Flushing DNS...','creating_restore':'Creating restore point...',
    'select_one':'Select at least one type','task_created':'Task created','failed_load':'Failed to load',
    // Extra keys
    'click_scan':'Click "Scan" to see files','last_cleaned':'Last Cleaned',
    'backup_desc':'Create a backup before making changes.','scan_desc':'Scan for invalid registry entries.',
    'restore_desc':'Restore registry from a backup.','sfc_desc':'System File Checker - scans and repairs files',
    'dism_desc':'Deployment Image Service - repairs Windows image','run_scan':'Run Scan','run_repair':'Run Repair',
    'system_restore':'System Restore','clear_icon_cache':'Clear Icon Cache','clear_icon_desc':'Fix broken icons',
    'check_disk':'Check Disk','check_disk_desc':'Scan drive for errors','output_log':'Output Log',
    'ready':'Ready...','all_categories':'All Categories','all_levels':'All Levels',
    'activity_logs':'Activity Logs','showing':'Showing','entries':'entries',
    'time':'Time','category':'Category','details':'Details','no_logs':'No logs found',
    // Hardware
    'temperatures':'Temperatures','temps_note':'Temperature monitoring may require Open Hardware Monitor.',
    'power_plans':'Power Plans','power_settings':'Power Settings','hibernate':'Hibernation',
    'hibernate_desc':'Save state to disk on power off','hardware_info':'Hardware Information',
    'motherboard':'Motherboard','memory':'Memory','graphics':'Graphics (GPU)','storage':'Storage',
    'disks':'Disks','cores':'cores','threads':'threads','slots':'slots',
    'benchmark':'System Benchmark','run_benchmark':'Run Benchmark','benchmark_running':'Running benchmark...',
    'benchmark_complete':'Benchmark complete','points':'points','rating':'Rating','overall':'Overall',
    'disk':'Disk','running':'Running...',
    // Optimization
    'disk_optimization':'Disk Optimization','virtual_memory':'Virtual Memory','current_pagefile':'Current Pagefile',
    'recommended':'Recommended','initial_size':'Initial Size','max_size':'Max Size','apply':'Apply',
    'performance_tweaks':'Performance Tweaks','clear_memory':'Clear Memory','clear_memory_desc':'Free standby memory',
    'disk_cleanup':'Disk Cleanup','disk_cleanup_desc':'Open Windows tool',
    'tip_ssd':'SSDs don\'t need defrag, only TRIM','tip_pagefile':'Recommended pagefile: 1.5x to 3x RAM',
    'tip_visual':'Disabling visual effects improves performance','tips':'Tips','health':'Health',
    'analyze':'Analyze','defrag':'Defragment','analyzing':'Analyzing','fragmented':'fragmented',
    'confirm_defrag':'Defragment drive','defrag_started':'Defragmentation started','invalid_values':'Invalid values',
    'confirm_pagefile':'Change pagefile? Restart required.','restart_required':'Restart required','clearing_memory':'Clearing memory...',
    'pf_auto_managed':'Pagefile is automatically managed by Windows',
  }
};

let lang = localStorage.getItem('qcs_lang') || 'pt';

function t(key) { return i18n[lang][key] || i18n['en'][key] || key; }

function setLang(l) {
  if (i18n[l]) {
    lang = l;
    localStorage.setItem('qcs_lang', l);
    // Update all i18n elements
    document.querySelectorAll('[data-i18n]').forEach(el => el.textContent = t(el.dataset.i18n));
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => el.placeholder = t(el.dataset.i18nPlaceholder));
    document.querySelectorAll('[data-i18n-key]').forEach(el => el.textContent = t(el.dataset.i18nKey));
    // Update selector
    const sel = document.getElementById('lang-select');
    if (sel) sel.value = l;
    // Update page title
    const pageTitle = document.querySelector('[data-page-title]');
    if (pageTitle) {
      const span = pageTitle.querySelector('[data-i18n]');
      if (span) span.textContent = t(span.dataset.i18n);
    }
    // Trigger custom event for dynamic content
    document.dispatchEvent(new CustomEvent('langChanged', { detail: { lang: l } }));
  }
}

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-i18n]').forEach(el => el.textContent = t(el.dataset.i18n));
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => el.placeholder = t(el.dataset.i18nPlaceholder));
  document.querySelectorAll('[data-i18n-key]').forEach(el => el.textContent = t(el.dataset.i18nKey));
  const sel = document.getElementById('lang-select');
  if (sel) sel.value = lang;
});

window.t = t;
window.setLang = setLang;
window.currentLang = () => lang;
