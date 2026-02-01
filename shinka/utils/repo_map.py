"""
Repository Map Generator for Evo-Software-Factory.

Generates lightweight structural maps of code repositories for LLM context.
Instead of sending entire codebase (50k+ tokens), sends only structure (500 tokens).
"""

import ast
import logging
from pathlib import Path
from typing import List, Dict, Set, Optional, Tuple
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class FileSignature:
    """Signature of a single file."""
    
    path: str
    language: str
    classes: List[str] = field(default_factory=list)
    functions: List[str] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    lines_of_code: int = 0
    
    def to_compact_string(self) -> str:
        """Convert to compact string representation."""
        parts = [f"{self.path}:"]
        
        if self.classes:
            parts.append(f"  Classes: {', '.join(self.classes)}")
        if self.functions:
            parts.append(f"  Functions: {', '.join(self.functions)}")
        if self.imports:
            # Show only first 3 imports to save space
            imports_str = ', '.join(self.imports[:3])
            if len(self.imports) > 3:
                imports_str += f" (+{len(self.imports) - 3} more)"
            parts.append(f"  Imports: {imports_str}")
        
        return "\n".join(parts)


@dataclass
class RepoMap:
    """Lightweight map of repository structure."""
    
    root_path: str
    files: List[FileSignature] = field(default_factory=list)
    total_files: int = 0
    total_lines: int = 0
    languages: Set[str] = field(default_factory=set)
    
    def to_string(self, max_files: Optional[int] = None) -> str:
        """
        Convert to string representation for LLM context.
        
        Args:
            max_files: Maximum number of files to include (None = all)
            
        Returns:
            Compact string representation
        """
        lines = [
            f"Repository: {self.root_path}",
            f"Files: {self.total_files}, Lines: {self.total_lines}, Languages: {', '.join(sorted(self.languages))}",
            "",
            "Structure:"
        ]
        
        files_to_show = self.files[:max_files] if max_files else self.files
        
        for file_sig in files_to_show:
            lines.append(file_sig.to_compact_string())
            lines.append("")  # Empty line between files
        
        if max_files and len(self.files) > max_files:
            lines.append(f"... and {len(self.files) - max_files} more files")
        
        return "\n".join(lines)
    
    def get_file_by_path(self, path: str) -> Optional[FileSignature]:
        """Get file signature by path."""
        for file_sig in self.files:
            if file_sig.path == path or file_sig.path.endswith(path):
                return file_sig
        return None


class RepoMapGenerator:
    """
    Generates repository maps for LLM context.
    
    Extracts only structure (classes, functions, imports) without bodies.
    This reduces context size from 50k+ tokens to ~500 tokens.
    """
    
    def __init__(
        self,
        exclude_patterns: Optional[List[str]] = None,
        max_file_size: int = 100_000  # Skip files larger than 100KB
    ):
        """
        Initialize generator.
        
        Args:
            exclude_patterns: Patterns to exclude (e.g., ['test_*', '__pycache__'])
            max_file_size: Maximum file size in bytes to process
        """
        self.exclude_patterns = exclude_patterns or [
            '__pycache__',
            '.git',
            '.pytest_cache',
            'node_modules',
            'venv',
            '.venv',
            'dist',
            'build',
            '*.pyc',
            '*.pyo',
            '*.egg-info'
        ]
        self.max_file_size = max_file_size
    
    def generate(self, repo_path: Path) -> RepoMap:
        """
        Generate repository map.
        
        Args:
            repo_path: Path to repository root
            
        Returns:
            RepoMap object
        """
        if not repo_path.exists():
            raise FileNotFoundError(f"Repository path not found: {repo_path}")
        
        repo_map = RepoMap(root_path=str(repo_path))
        
        # Find all code files
        code_files = self._find_code_files(repo_path)
        
        for file_path in code_files:
            try:
                file_sig = self._extract_file_signature(file_path, repo_path)
                if file_sig:
                    repo_map.files.append(file_sig)
                    repo_map.total_files += 1
                    repo_map.total_lines += file_sig.lines_of_code
                    repo_map.languages.add(file_sig.language)
            except Exception as e:
                logger.warning(f"Failed to process {file_path}: {e}")
        
        # Sort files by path for consistent output
        repo_map.files.sort(key=lambda f: f.path)
        
        return repo_map
    
    def _find_code_files(self, repo_path: Path) -> List[Path]:
        """Find all code files in repository."""
        code_extensions = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.go': 'go',
            '.rs': 'rust',
            '.rb': 'ruby',
            '.php': 'php'
        }
        
        code_files = []
        
        for ext in code_extensions.keys():
            for file_path in repo_path.rglob(f"*{ext}"):
                # Check if file should be excluded
                if self._should_exclude(file_path, repo_path):
                    continue
                
                # Check file size
                if file_path.stat().st_size > self.max_file_size:
                    logger.warning(f"Skipping large file: {file_path}")
                    continue
                
                code_files.append(file_path)
        
        return code_files
    
    def _should_exclude(self, file_path: Path, repo_path: Path) -> bool:
        """Check if file should be excluded."""
        relative_path = str(file_path.relative_to(repo_path))
        
        for pattern in self.exclude_patterns:
            if pattern in relative_path:
                return True
            
            # Handle wildcard patterns
            if '*' in pattern:
                import fnmatch
                if fnmatch.fnmatch(relative_path, pattern):
                    return True
        
        return False
    
    def _extract_file_signature(
        self, file_path: Path, repo_path: Path
    ) -> Optional[FileSignature]:
        """Extract signature from a single file."""
        relative_path = str(file_path.relative_to(repo_path))
        
        # Determine language
        language = self._detect_language(file_path)
        
        if language == 'python':
            return self._extract_python_signature(file_path, relative_path)
        else:
            # For non-Python files, just count lines
            try:
                content = file_path.read_text(encoding='utf-8', errors='ignore')
                lines = len(content.splitlines())
                return FileSignature(
                    path=relative_path,
                    language=language,
                    lines_of_code=lines
                )
            except Exception as e:
                logger.warning(f"Failed to read {file_path}: {e}")
                return None
    
    def _detect_language(self, file_path: Path) -> str:
        """Detect programming language from file extension."""
        ext_to_lang = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.go': 'go',
            '.rs': 'rust',
            '.rb': 'ruby',
            '.php': 'php'
        }
        return ext_to_lang.get(file_path.suffix, 'unknown')
    
    def _extract_python_signature(
        self, file_path: Path, relative_path: str
    ) -> Optional[FileSignature]:
        """Extract signature from Python file using AST."""
        try:
            content = file_path.read_text(encoding='utf-8')
            tree = ast.parse(content, filename=str(file_path))
            
            classes = []
            functions = []
            imports = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Extract class name and methods
                    methods = [
                        m.name for m in node.body 
                        if isinstance(m, ast.FunctionDef)
                    ]
                    if methods:
                        classes.append(f"{node.name}({', '.join(methods[:3])}{'...' if len(methods) > 3 else ''})")
                    else:
                        classes.append(node.name)
                
                elif isinstance(node, ast.FunctionDef):
                    # Only top-level functions (not methods)
                    if isinstance(getattr(node, 'parent', None), ast.Module) or not hasattr(node, 'parent'):
                        # Add function signature
                        args = [arg.arg for arg in node.args.args]
                        if args:
                            functions.append(f"{node.name}({', '.join(args[:3])}{'...' if len(args) > 3 else ''})")
                        else:
                            functions.append(f"{node.name}()")
                
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            imports.append(alias.name)
                    else:  # ImportFrom
                        if node.module:
                            imports.append(node.module)
            
            lines = len(content.splitlines())
            
            return FileSignature(
                path=relative_path,
                language='python',
                classes=classes,
                functions=functions,
                imports=list(set(imports)),  # Remove duplicates
                lines_of_code=lines
            )
            
        except SyntaxError as e:
            logger.warning(f"Syntax error in {file_path}: {e}")
            # Return basic signature
            try:
                content = file_path.read_text(encoding='utf-8')
                return FileSignature(
                    path=relative_path,
                    language='python',
                    lines_of_code=len(content.splitlines())
                )
            except:
                return None
        except Exception as e:
            logger.warning(f"Failed to parse {file_path}: {e}")
            return None


def generate_repo_map(
    repo_path: Path,
    exclude_patterns: Optional[List[str]] = None,
    max_files: Optional[int] = None
) -> str:
    """
    Convenience function to generate repo map string.
    
    Args:
        repo_path: Path to repository
        exclude_patterns: Patterns to exclude
        max_files: Maximum files to include in output
        
    Returns:
        String representation of repo map
    """
    generator = RepoMapGenerator(exclude_patterns=exclude_patterns)
    repo_map = generator.generate(repo_path)
    return repo_map.to_string(max_files=max_files)
