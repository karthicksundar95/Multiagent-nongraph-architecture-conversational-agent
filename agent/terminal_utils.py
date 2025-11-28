"""
Fancy terminal output utilities with colors and formatting.
"""

class Colors:
    """ANSI color codes for terminal output."""
    # Reset
    RESET = '\033[0m'
    
    # Text colors
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    
    # Bright colors
    BRIGHT_BLACK = '\033[90m'
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    BRIGHT_WHITE = '\033[97m'
    
    # Background colors
    BG_BLACK = '\033[40m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'
    BG_BLUE = '\033[44m'
    BG_MAGENTA = '\033[45m'
    BG_CYAN = '\033[46m'
    BG_WHITE = '\033[47m'
    
    # Styles
    BOLD = '\033[1m'
    DIM = '\033[2m'
    ITALIC = '\033[3m'
    UNDERLINE = '\033[4m'
    BLINK = '\033[5m'
    REVERSE = '\033[7m'


class TerminalPrinter:
    """Fancy terminal printing utilities."""
    
    @staticmethod
    def print_header(title: str, icon: str = "🔹", color: str = Colors.CYAN):
        """Print a section header with box."""
        width = 70
        print(f"\n{color}{'═' * width}{Colors.RESET}")
        print(f"{color}{Colors.BOLD}{icon} {title}{Colors.RESET}")
        print(f"{color}{'═' * width}{Colors.RESET}\n")
    
    @staticmethod
    def print_phase(phase_name: str, icon: str = "▶", color: str = Colors.BRIGHT_BLUE):
        """Print a phase indicator."""
        print(f"\n{color}{Colors.BOLD}{'─' * 70}{Colors.RESET}")
        print(f"{color}{Colors.BOLD}{icon} PHASE: {phase_name}{Colors.RESET}")
        print(f"{color}{'─' * 70}{Colors.RESET}\n")
    
    @staticmethod
    def print_info(label: str, value: str, color: str = Colors.CYAN):
        """Print labeled information."""
        print(f"{color}  {label}:{Colors.RESET} {value}")
    
    @staticmethod
    def print_success(message: str, icon: str = "✅"):
        """Print success message."""
        print(f"\n{Colors.BRIGHT_GREEN}{Colors.BOLD}{icon} {message}{Colors.RESET}\n")
    
    @staticmethod
    def print_warning(message: str, icon: str = "⚠️"):
        """Print warning message."""
        print(f"\n{Colors.BRIGHT_YELLOW}{Colors.BOLD}{icon} {message}{Colors.RESET}\n")
    
    @staticmethod
    def print_error(message: str, icon: str = "❌"):
        """Print error message."""
        print(f"\n{Colors.BRIGHT_RED}{Colors.BOLD}{icon} {message}{Colors.RESET}\n")
    
    @staticmethod
    def print_code(code: str, language: str = "python"):
        """Print code block."""
        print(f"\n{Colors.BRIGHT_BLACK}{Colors.BG_BLACK}{'─' * 70}{Colors.RESET}")
        print(f"{Colors.YELLOW}[CODE - {language.upper()}]{Colors.RESET}")
        print(f"{Colors.BRIGHT_BLACK}{Colors.BG_BLACK}{'─' * 70}{Colors.RESET}")
        print(f"{Colors.WHITE}{code}{Colors.RESET}")
        print(f"{Colors.BRIGHT_BLACK}{Colors.BG_BLACK}{'─' * 70}{Colors.RESET}\n")
    
    @staticmethod
    def print_json(data: dict, title: str = "JSON Output"):
        """Print JSON data in a formatted box."""
        import json
        print(f"\n{Colors.BRIGHT_MAGENTA}{'─' * 70}{Colors.RESET}")
        print(f"{Colors.BRIGHT_MAGENTA}{Colors.BOLD}📋 {title}{Colors.RESET}")
        print(f"{Colors.BRIGHT_MAGENTA}{'─' * 70}{Colors.RESET}")
        print(f"{Colors.WHITE}{json.dumps(data, indent=2, ensure_ascii=False)}{Colors.RESET}")
        print(f"{Colors.BRIGHT_MAGENTA}{'─' * 70}{Colors.RESET}\n")
    
    @staticmethod
    def print_step(step_num: int, description: str, step_type: str = "CODE"):
        """Print step information."""
        type_colors = {
            "CODE": Colors.BRIGHT_CYAN,
            "CONCLUDE": Colors.BRIGHT_GREEN,
            "NOP": Colors.BRIGHT_YELLOW
        }
        color = type_colors.get(step_type, Colors.WHITE)
        icons = {
            "CODE": "⚙️",
            "CONCLUDE": "💡",
            "NOP": "❓"
        }
        icon = icons.get(step_type, "•")
        
        print(f"\n{Colors.BRIGHT_BLUE}{'═' * 70}{Colors.RESET}")
        print(f"{color}{Colors.BOLD}{icon} STEP {step_num}: {description}{Colors.RESET}")
        print(f"{Colors.BRIGHT_BLUE}{Colors.DIM}Type: {step_type}{Colors.RESET}")
        print(f"{Colors.BRIGHT_BLUE}{'═' * 70}{Colors.RESET}\n")
    
    @staticmethod
    def print_result(label: str, result: str, success: bool = True):
        """Print execution result."""
        color = Colors.BRIGHT_GREEN if success else Colors.BRIGHT_RED
        icon = "✅" if success else "❌"
        print(f"\n{color}{Colors.BOLD}{icon} {label}{Colors.RESET}")
        print(f"{Colors.WHITE}{result[:500]}{'...' if len(result) > 500 else ''}{Colors.RESET}\n")
    
    @staticmethod
    def print_memory_info(memory_type: str, count: int = 0):
        """Print memory information."""
        icons = {
            "long_term": "🗄️",
            "short_term": "📝",
            "user_preferences": "⭐",
            "session_logs": "📚"
        }
        icon = icons.get(memory_type, "🧠")
        print(f"{Colors.BRIGHT_MAGENTA}{icon} {memory_type.replace('_', ' ').title()}: {count} entries{Colors.RESET}")
    
    @staticmethod
    def print_final_output(output: str, confidence: float = 0.0):
        """Print final output in a prominent box."""
        print(f"\n{Colors.BRIGHT_GREEN}{'═' * 70}{Colors.RESET}")
        print(f"{Colors.BRIGHT_GREEN}{Colors.BOLD}🎯 FINAL OUTPUT{Colors.RESET}")
        print(f"{Colors.BRIGHT_GREEN}{'═' * 70}{Colors.RESET}")
        print(f"{Colors.WHITE}{Colors.BOLD}{output}{Colors.RESET}")
        if confidence > 0:
            conf_color = Colors.BRIGHT_GREEN if confidence > 0.8 else Colors.BRIGHT_YELLOW if confidence > 0.5 else Colors.BRIGHT_RED
            print(f"\n{conf_color}Confidence: {confidence:.2%}{Colors.RESET}")
        print(f"{Colors.BRIGHT_GREEN}{'═' * 70}{Colors.RESET}\n")
    
    @staticmethod
    def print_guardrail_result(evaluation_type: str, passed: bool, risk_level: str, action: str, issues: list = None):
        """Print guardrail evaluation result in a fancy way."""
        risk_colors = {
            "low": Colors.BRIGHT_GREEN,
            "medium": Colors.BRIGHT_YELLOW,
            "high": Colors.BRIGHT_RED,
            "critical": Colors.BRIGHT_RED
        }
        risk_color = risk_colors.get(risk_level.lower(), Colors.WHITE)
        
        status_icon = "✅" if passed else "⚠️"
        status_text = "PASSED" if passed else "BLOCKED"
        status_color = Colors.BRIGHT_GREEN if passed else Colors.BRIGHT_RED
        
        print(f"\n{Colors.BRIGHT_CYAN}{'─' * 70}{Colors.RESET}")
        print(f"{Colors.BRIGHT_CYAN}{Colors.BOLD}🛡️  GUARDRAIL: {evaluation_type.upper()}{Colors.RESET}")
        print(f"{Colors.BRIGHT_CYAN}{'─' * 70}{Colors.RESET}")
        print(f"{status_color}{status_icon} Status: {status_text}{Colors.RESET}")
        print(f"{risk_color}Risk Level: {risk_level.upper()}{Colors.RESET}")
        print(f"{Colors.CYAN}Action: {action.upper()}{Colors.RESET}")
        if issues:
            print(f"{Colors.YELLOW}Issues: {', '.join(issues[:3])}{'...' if len(issues) > 3 else ''}{Colors.RESET}")
        print(f"{Colors.BRIGHT_CYAN}{'─' * 70}{Colors.RESET}\n")
    
    @staticmethod
    def print_eval_result(overall_score: float, scores: dict = None):
        """Print evaluation result in a fancy way."""
        # Scores are on 0-10 scale, normalize for display
        normalized_overall = overall_score / 10.0 if overall_score > 1.0 else overall_score
        score_color = Colors.BRIGHT_GREEN if normalized_overall >= 0.8 else Colors.BRIGHT_YELLOW if normalized_overall >= 0.5 else Colors.BRIGHT_RED
        score_icon = "⭐" if normalized_overall >= 0.8 else "📊" if normalized_overall >= 0.5 else "📉"
        
        # Determine if scores are on 0-10 scale or 0-1 scale
        max_score = 10.0 if overall_score > 1.0 else 1.0
        
        print(f"\n{Colors.BRIGHT_MAGENTA}{'─' * 70}{Colors.RESET}")
        print(f"{Colors.BRIGHT_MAGENTA}{Colors.BOLD}📊 EVALUATION RESULT{Colors.RESET}")
        print(f"{Colors.BRIGHT_MAGENTA}{'─' * 70}{Colors.RESET}")
        print(f"{score_color}{score_icon} Overall Score: {overall_score:.2f}/{max_score:.0f} ({normalized_overall*100:.0f}%){Colors.RESET}")
        
        if scores:
            print(f"\n{Colors.CYAN}Detailed Scores:{Colors.RESET}")
            for metric, value in scores.items():
                if metric != "overall_score" and isinstance(value, (int, float)):
                    # Normalize value to 0-1 for bar display
                    normalized_value = value / 10.0 if value > 1.0 else value
                    bar_length = int(normalized_value * 20)
                    bar = "█" * bar_length + "░" * (20 - bar_length)
                    # Format metric name to fit on one line
                    metric_display = metric.replace("_", " ").title()[:18]
                    print(f"  {Colors.WHITE}{metric_display:18s}{Colors.RESET} {bar} {value:.2f}")
        
        print(f"{Colors.BRIGHT_MAGENTA}{'─' * 70}{Colors.RESET}\n")

