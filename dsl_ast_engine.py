import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


# --- 1. Strictly Immutable AST Nodes & Execution Result ---
class ASTNode:
    pass


@dataclass(frozen=True)
class CmpNode(ASTNode):
    attr: str
    op: str
    threshold: float


@dataclass(frozen=True)
class SkillsNode(ASTNode):
    skills: Tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "skills", tuple(self.skills))


@dataclass(frozen=True)
class LogicNode(ASTNode):
    op: str
    left: ASTNode
    right: ASTNode


@dataclass(frozen=True)
class NotNode(ASTNode):
    operand: ASTNode


@dataclass(frozen=True)
class ActionNode(ASTNode):
    kind: str
    value: Optional[Any] = None


@dataclass(frozen=True)
class RuleNode(ASTNode):
    cond: ASTNode
    then_act: ActionNode
    else_act: Optional[ActionNode] = None


@dataclass(frozen=True)
class DSLExecutionResult:
    passed: bool
    action_taken: str
    score_delta: int = 0
    messages: Tuple[str, ...] = ()
    trace: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "messages", tuple(self.messages))
        object.__setattr__(self, "trace", tuple(self.trace))


# --- 2. Lexer ---
_TOKEN_RE = re.compile(
    r'(?P<STR>"[^"]*")|(?P<OP>>=|<=|==|>|<)|(?P<NUM>\d+(?:\.\d+)?)|'
    r'(?P<LP>\()|(?P<RP>\))|(?P<COMMA>,)|(?P<WORD>[A-Za-z_]\w*)|(?P<SKIP>\s+)'
)


# @requires: text is a non-empty str
# @effects: returns ordered (kind, value) tokens; raises ValueError on invalid token
def tokenize(text: str) -> List[Tuple[str, str]]:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Precondition violated: DSL text must be non-empty.")
    tokens, pos = [], 0
    while pos < len(text):
        m = _TOKEN_RE.match(text, pos)
        if not m:
            raise ValueError(f"Unexpected token near: {text[pos:pos+15]!r}")
        if m.lastgroup != "SKIP":
            tokens.append((m.lastgroup, m.group()))
        pos = m.end()
    return tokens


# --- 3. Recursive-Descent Parser (Tokens -> Immutable AST) ---
class DSLParser:
    def __init__(self, tokens: List[Tuple[str, str]]):
        self.tokens, self.pos = tuple(tokens), 0

    def _peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _take(self, kind=None, val=None) -> Tuple[str, str]:
        tok = self._peek()
        if not tok:
            raise ValueError("Unexpected end of DSL rule.")
        if kind and tok[0] != kind:
            raise ValueError(f"Expected {kind}, got {tok[0]} ({tok[1]!r}).")
        if val and tok[1].upper() != val.upper():
            raise ValueError(f"Expected {val!r}, got {tok[1]!r}.")
        self.pos += 1
        return tok

    def _is_word(self, w: str) -> bool:
        t = self._peek()
        return bool(t and t[0] == "WORD" and t[1].upper() == w)

    # @requires: valid token stream in self.tokens
    # @effects: returns immutable RuleNode AST
    def parse(self) -> RuleNode:
        if self._is_word("IF"):
            self._take("WORD", "IF")
            cond = self._or()
            self._take("WORD", "THEN")
            then_act = self._action()
            else_act = (self._take("WORD", "ELSE"), self._action())[1] if self._is_word("ELSE") else None
            return RuleNode(cond, then_act, else_act)
        return RuleNode(self._or(), ActionNode("ACCEPT"), ActionNode("REJECT"))

    def _or(self) -> ASTNode:
        node = self._and()
        while self._is_word("OR"):
            self._take("WORD", "OR")
            node = LogicNode("OR", node, self._and())
        return node

    def _and(self) -> ASTNode:
        node = self._not()
        while self._is_word("AND"):
            self._take("WORD", "AND")
            node = LogicNode("AND", node, self._not())
        return node

    def _not(self) -> ASTNode:
        if self._is_word("NOT"):
            self._take("WORD", "NOT")
            return NotNode(self._not())
        return self._primary()

    def _primary(self) -> ASTNode:
        t = self._peek()
        if not t:
            raise ValueError("Expected condition in DSL.")
        if t[0] == "LP":
            self._take("LP")
            node = self._or()
            self._take("RP")
            return node
        attr = self._take("WORD")[1].upper()
        if attr == "SKILLS":
            self._take("WORD", "CONTAINS")
            self._take("LP")
            skills = [self._take("STR")[1].strip('"')]
            while self._peek() and self._peek()[0] == "COMMA":
                self._take("COMMA")
                skills.append(self._take("STR")[1].strip('"'))
            self._take("RP")
            return SkillsNode(tuple(skills))
        if attr in {"CGPA", "SEMESTER", "EXPERIENCE"}:
            return CmpNode(attr, self._take("OP")[1], float(self._take("NUM")[1]))
        raise ValueError(f"Unknown DSL attribute: {attr!r}")

    def _action(self) -> ActionNode:
        kind = self._take("WORD")[1].upper()
        if kind == "BOOST":
            return ActionNode(kind, int(float(self._take("NUM")[1])))
        if kind in {"LOG", "FLAG"} and self._peek() and self._peek()[0] == "STR":
            return ActionNode(kind, self._take("STR")[1].strip('"'))
        if kind in {"ACCEPT", "REJECT", "LOG", "FLAG"}:
            return ActionNode(kind)
        raise ValueError(f"Unknown DSL action: {kind!r}")


# --- 4. Execution Engine ---
_ATTR_MAP = {"CGPA": "cgpa", "SEMESTER": "semester", "EXPERIENCE": "experience_months"}
_OPS = {
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: abs(a - b) < 1e-6,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
}


class DSLExecutionEngine:
    # @requires: dsl_text is a valid non-empty DSL policy str
    # @effects: returns immutable RuleNode AST
    def compile(self, dsl_text: str) -> RuleNode:
        rule = DSLParser(tokenize(dsl_text.strip())).parse()
        assert isinstance(rule, RuleNode), "compile() must return RuleNode."
        return rule

    # @requires: node is ASTNode, stu is dict, trace & msgs are lists
    # @effects: returns bool result and appends trace/msgs
    def _eval(self, node: ASTNode, stu: Dict[str, Any], trace: List[str], msgs: List[str]) -> bool:
        if isinstance(node, CmpNode):
            val = float(stu.get(_ATTR_MAP[node.attr]) or 0)
            ok = _OPS[node.op](val, node.threshold)
            trace.append(f"[AST_EVAL] {node.attr} ({val}) {node.op} {node.threshold} -> {ok}")
            if not ok:
                msgs.append(f"Failed {node.attr} {node.op} {node.threshold} (has {val})")
            return ok
        if isinstance(node, SkillsNode):
            have = {s.lower() for s in stu.get("skills", [])}
            missing = [s for s in node.skills if s.lower() not in have]
            ok = not missing
            trace.append(f"[AST_EVAL] SKILLS CONTAINS {list(node.skills)} -> {ok}")
            if missing:
                msgs.append(f"Missing skills: {', '.join(missing)}")
            return ok
        if isinstance(node, NotNode):
            ok = not self._eval(node.operand, stu, trace, msgs)
            trace.append(f"[AST_EVAL] NOT -> {ok}")
            return ok
        if isinstance(node, LogicNode):
            l = self._eval(node.left, stu, trace, msgs)
            r = self._eval(node.right, stu, trace, msgs)
            ok = (l and r) if node.op == "AND" else (l or r)
            trace.append(f"[AST_EVAL] ({l} {node.op} {r}) -> {ok}")
            return ok
        raise ValueError(f"Unsupported node: {type(node).__name__}")

    # @requires: rule is RuleNode, student is dict
    # @effects: returns immutable DSLExecutionResult
    def execute(self, rule: RuleNode, student: Dict[str, Any]) -> DSLExecutionResult:
        if not isinstance(rule, RuleNode):
            raise ValueError("Precondition violated: rule must be a RuleNode.")
        if not isinstance(student, dict):
            raise ValueError("Precondition violated: student must be a dict.")

        trace: List[str] = []
        msgs: List[str] = []
        passed = self._eval(rule.cond, student, trace, msgs)
        act = rule.then_act if passed else rule.else_act
        if not act:
            return DSLExecutionResult(passed, "NONE", 0, tuple(msgs), tuple(trace))
        delta = int(act.value) if act.kind == "BOOST" else 0
        if act.value and act.kind in {"LOG", "FLAG"}:
            msgs.append(f"[{act.kind}] {act.value}")
        trace.append(f"[AST_ACTION] Executed {act.kind} (value={act.value})")
        return DSLExecutionResult(passed, act.kind, delta, tuple(msgs), tuple(trace))