"""
ANTLR4 PolicyDSL parser, custom ErrorListener, and Visitor-based AST builder.

Public API:
  - parse_policy(policy: str) -> (ast_or_none, errors)
  - validate_policy(policy: str) -> (is_valid, errors)
  - evaluate_policy(policy: str, student) -> (passed, reasons)
"""

from typing import Any, List, Optional, Tuple
from antlr4 import CommonTokenStream, InputStream
from antlr4.error.ErrorListener import ErrorListener

from .ast_nodes import (
    ASTNode,
    BinaryOpNode,
    ComparisonNode,
    NotNode,
    SkillsContainsNode,
    evaluate_ast,
)
from .generated.PolicyDSLLexer import PolicyDSLLexer
from .generated.PolicyDSLParser import PolicyDSLParser
from .generated.PolicyDSLVisitor import PolicyDSLVisitor


class PolicyErrorListener(ErrorListener):
    """
    Captures ANTLR lexer/parser syntax errors instead of printing to stderr
    or crashing the application.
    """

    def __init__(self) -> None:
        super().__init__()
        self.errors: List[str] = []

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e) -> None:
        self.errors.append(f"Line {line}:{column} - {msg}")


class PolicyASTBuilder(PolicyDSLVisitor):
    """
    Walks the ANTLR Parse Tree (CST) and returns a clean, immutable AST.
    Why Visitor over Listener? Each `visit*` method returns the child AST node
    directly, so no manual stack is required.
    """

    def visitPolicy(self, ctx: PolicyDSLParser.PolicyContext) -> ASTNode:
        return self.visit(ctx.orExpr())

    def visitOrExpr(self, ctx: PolicyDSLParser.OrExprContext) -> ASTNode:
        node = self.visit(ctx.andExpr(0))
        for i in range(1, len(ctx.andExpr())):
            right = self.visit(ctx.andExpr(i))
            node = BinaryOpNode("OR", node, right)
        return node

    def visitAndExpr(self, ctx: PolicyDSLParser.AndExprContext) -> ASTNode:
        node = self.visit(ctx.notExpr(0))
        for i in range(1, len(ctx.notExpr())):
            right = self.visit(ctx.notExpr(i))
            node = BinaryOpNode("AND", node, right)
        return node

    def visitNotExpr(self, ctx: PolicyDSLParser.NotExprContext) -> ASTNode:
        if ctx.NOT():
            return NotNode(self.visit(ctx.notExpr()))
        return self.visit(ctx.atom())

    def visitAtom(self, ctx: PolicyDSLParser.AtomContext) -> ASTNode:
        if ctx.orExpr():
            return self.visit(ctx.orExpr())
        if ctx.comparison():
            return self.visit(ctx.comparison())
        return self.visit(ctx.skillsClause())

    def visitComparison(self, ctx: PolicyDSLParser.ComparisonContext) -> ComparisonNode:
        attr = ctx.numAttr().getText().upper()
        op = ctx.compOp().getText()
        value = float(ctx.NUMBER().getText())
        return ComparisonNode(attribute=attr, operator=op, value=value)

    def visitSkillsClause(self, ctx: PolicyDSLParser.SkillsClauseContext) -> SkillsContainsNode:
        skills = tuple(
            tok.getText()[1:-1].replace('\\"', '"').replace("\\\\", "\\")
            for tok in ctx.stringList().STRING()
        )
        return SkillsContainsNode(skills=skills)


def parse_policy(policy: str) -> Tuple[Optional[ASTNode], List[str]]:
    """
    Parses a DSL policy string into an immutable AST.
    Recovers gracefully from syntax errors without raising exceptions.

    Returns:
        (None, [])            if policy is empty/blank
        (ast, [])             if valid
        (None, error_list)    if syntax errors occurred
    """
    text = (policy or "").strip()
    if not text:
        return None, []

    error_listener = PolicyErrorListener()

    lexer = PolicyDSLLexer(InputStream(text))
    lexer.removeErrorListeners()
    lexer.addErrorListener(error_listener)

    tokens = CommonTokenStream(lexer)

    parser = PolicyDSLParser(tokens)
    parser.removeErrorListeners()
    parser.addErrorListener(error_listener)

    tree = parser.policy()

    if error_listener.errors:
        return None, error_listener.errors

    builder = PolicyASTBuilder()
    ast = builder.visit(tree)
    return ast, []


def validate_policy(policy: str) -> Tuple[bool, List[str]]:
    """Validates DSL syntax using ANTLR4. Empty policy is considered valid."""
    _, errors = parse_policy(policy)
    return len(errors) == 0, errors


def evaluate_policy(policy: str, student: Any) -> Tuple[bool, List[str]]:
    """
    Parses and evaluates a DSL policy against a student dict or CandidateProfile.
    Empty policy passes with no failure reasons.
    """
    text = (policy or "").strip()
    if not text:
        return True, []

    ast, errors = parse_policy(text)
    if errors or ast is None:
        return False, errors

    return evaluate_ast(ast, student)
