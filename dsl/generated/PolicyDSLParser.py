# Generated from dsl/PolicyDSL.g4 by ANTLR 4.9.3
# encoding: utf-8
from antlr4 import *
from io import StringIO
import sys
if sys.version_info[1] > 5:
	from typing import TextIO
else:
	from typing.io import TextIO


def serializedATN():
    with StringIO() as buf:
        buf.write("\3\u608b\ua72a\u8133\ub9ed\u417c\u3be7\u7786\u5964\3\26")
        buf.write("M\4\2\t\2\4\3\t\3\4\4\t\4\4\5\t\5\4\6\t\6\4\7\t\7\4\b")
        buf.write("\t\b\4\t\t\t\4\n\t\n\4\13\t\13\3\2\3\2\3\2\3\3\3\3\3\3")
        buf.write("\7\3\35\n\3\f\3\16\3 \13\3\3\4\3\4\3\4\7\4%\n\4\f\4\16")
        buf.write("\4(\13\4\3\5\3\5\3\5\5\5-\n\5\3\6\3\6\3\6\3\6\3\6\3\6")
        buf.write("\5\6\65\n\6\3\7\3\7\3\7\3\7\3\b\3\b\3\t\3\t\3\n\3\n\3")
        buf.write("\n\3\n\3\n\3\n\3\13\3\13\3\13\7\13H\n\13\f\13\16\13K\13")
        buf.write("\13\3\13\2\2\f\2\4\6\b\n\f\16\20\22\24\2\4\3\2\3\5\3\2")
        buf.write("\13\20\2H\2\26\3\2\2\2\4\31\3\2\2\2\6!\3\2\2\2\b,\3\2")
        buf.write("\2\2\n\64\3\2\2\2\f\66\3\2\2\2\16:\3\2\2\2\20<\3\2\2\2")
        buf.write("\22>\3\2\2\2\24D\3\2\2\2\26\27\5\4\3\2\27\30\7\2\2\3\30")
        buf.write("\3\3\2\2\2\31\36\5\6\4\2\32\33\7\t\2\2\33\35\5\6\4\2\34")
        buf.write("\32\3\2\2\2\35 \3\2\2\2\36\34\3\2\2\2\36\37\3\2\2\2\37")
        buf.write("\5\3\2\2\2 \36\3\2\2\2!&\5\b\5\2\"#\7\b\2\2#%\5\b\5\2")
        buf.write("$\"\3\2\2\2%(\3\2\2\2&$\3\2\2\2&\'\3\2\2\2\'\7\3\2\2\2")
        buf.write("(&\3\2\2\2)*\7\n\2\2*-\5\b\5\2+-\5\n\6\2,)\3\2\2\2,+\3")
        buf.write("\2\2\2-\t\3\2\2\2./\7\21\2\2/\60\5\4\3\2\60\61\7\22\2")
        buf.write("\2\61\65\3\2\2\2\62\65\5\f\7\2\63\65\5\22\n\2\64.\3\2")
        buf.write("\2\2\64\62\3\2\2\2\64\63\3\2\2\2\65\13\3\2\2\2\66\67\5")
        buf.write("\16\b\2\678\5\20\t\289\7\24\2\29\r\3\2\2\2:;\t\2\2\2;")
        buf.write("\17\3\2\2\2<=\t\3\2\2=\21\3\2\2\2>?\7\6\2\2?@\7\7\2\2")
        buf.write("@A\7\21\2\2AB\5\24\13\2BC\7\22\2\2C\23\3\2\2\2DI\7\25")
        buf.write("\2\2EF\7\23\2\2FH\7\25\2\2GE\3\2\2\2HK\3\2\2\2IG\3\2\2")
        buf.write("\2IJ\3\2\2\2J\25\3\2\2\2KI\3\2\2\2\7\36&,\64I")
        return buf.getvalue()


class PolicyDSLParser ( Parser ):

    grammarFileName = "PolicyDSL.g4"

    atn = ATNDeserializer().deserialize(serializedATN())

    decisionsToDFA = [ DFA(ds, i) for i, ds in enumerate(atn.decisionToState) ]

    sharedContextCache = PredictionContextCache()

    literalNames = [ "<INVALID>", "<INVALID>", "<INVALID>", "<INVALID>", 
                     "<INVALID>", "<INVALID>", "<INVALID>", "<INVALID>", 
                     "<INVALID>", "'>='", "'<='", "'=='", "'!='", "'>'", 
                     "'<'", "'('", "')'", "','" ]

    symbolicNames = [ "<INVALID>", "CGPA", "SEMESTER", "EXPERIENCE", "SKILLS", 
                      "CONTAINS", "AND", "OR", "NOT", "GTE", "LTE", "EQ", 
                      "NEQ", "GT", "LT", "LPAREN", "RPAREN", "COMMA", "NUMBER", 
                      "STRING", "WS" ]

    RULE_policy = 0
    RULE_orExpr = 1
    RULE_andExpr = 2
    RULE_notExpr = 3
    RULE_atom = 4
    RULE_comparison = 5
    RULE_numAttr = 6
    RULE_compOp = 7
    RULE_skillsClause = 8
    RULE_stringList = 9

    ruleNames =  [ "policy", "orExpr", "andExpr", "notExpr", "atom", "comparison", 
                   "numAttr", "compOp", "skillsClause", "stringList" ]

    EOF = Token.EOF
    CGPA=1
    SEMESTER=2
    EXPERIENCE=3
    SKILLS=4
    CONTAINS=5
    AND=6
    OR=7
    NOT=8
    GTE=9
    LTE=10
    EQ=11
    NEQ=12
    GT=13
    LT=14
    LPAREN=15
    RPAREN=16
    COMMA=17
    NUMBER=18
    STRING=19
    WS=20

    def __init__(self, input:TokenStream, output:TextIO = sys.stdout):
        super().__init__(input, output)
        self.checkVersion("4.9.3")
        self._interp = ParserATNSimulator(self, self.atn, self.decisionsToDFA, self.sharedContextCache)
        self._predicates = None




    class PolicyContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def orExpr(self):
            return self.getTypedRuleContext(PolicyDSLParser.OrExprContext,0)


        def EOF(self):
            return self.getToken(PolicyDSLParser.EOF, 0)

        def getRuleIndex(self):
            return PolicyDSLParser.RULE_policy

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitPolicy" ):
                return visitor.visitPolicy(self)
            else:
                return visitor.visitChildren(self)




    def policy(self):

        localctx = PolicyDSLParser.PolicyContext(self, self._ctx, self.state)
        self.enterRule(localctx, 0, self.RULE_policy)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 20
            self.orExpr()
            self.state = 21
            self.match(PolicyDSLParser.EOF)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class OrExprContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def andExpr(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(PolicyDSLParser.AndExprContext)
            else:
                return self.getTypedRuleContext(PolicyDSLParser.AndExprContext,i)


        def OR(self, i:int=None):
            if i is None:
                return self.getTokens(PolicyDSLParser.OR)
            else:
                return self.getToken(PolicyDSLParser.OR, i)

        def getRuleIndex(self):
            return PolicyDSLParser.RULE_orExpr

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitOrExpr" ):
                return visitor.visitOrExpr(self)
            else:
                return visitor.visitChildren(self)




    def orExpr(self):

        localctx = PolicyDSLParser.OrExprContext(self, self._ctx, self.state)
        self.enterRule(localctx, 2, self.RULE_orExpr)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 23
            self.andExpr()
            self.state = 28
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==PolicyDSLParser.OR:
                self.state = 24
                self.match(PolicyDSLParser.OR)
                self.state = 25
                self.andExpr()
                self.state = 30
                self._errHandler.sync(self)
                _la = self._input.LA(1)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class AndExprContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def notExpr(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(PolicyDSLParser.NotExprContext)
            else:
                return self.getTypedRuleContext(PolicyDSLParser.NotExprContext,i)


        def AND(self, i:int=None):
            if i is None:
                return self.getTokens(PolicyDSLParser.AND)
            else:
                return self.getToken(PolicyDSLParser.AND, i)

        def getRuleIndex(self):
            return PolicyDSLParser.RULE_andExpr

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitAndExpr" ):
                return visitor.visitAndExpr(self)
            else:
                return visitor.visitChildren(self)




    def andExpr(self):

        localctx = PolicyDSLParser.AndExprContext(self, self._ctx, self.state)
        self.enterRule(localctx, 4, self.RULE_andExpr)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 31
            self.notExpr()
            self.state = 36
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==PolicyDSLParser.AND:
                self.state = 32
                self.match(PolicyDSLParser.AND)
                self.state = 33
                self.notExpr()
                self.state = 38
                self._errHandler.sync(self)
                _la = self._input.LA(1)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class NotExprContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def NOT(self):
            return self.getToken(PolicyDSLParser.NOT, 0)

        def notExpr(self):
            return self.getTypedRuleContext(PolicyDSLParser.NotExprContext,0)


        def atom(self):
            return self.getTypedRuleContext(PolicyDSLParser.AtomContext,0)


        def getRuleIndex(self):
            return PolicyDSLParser.RULE_notExpr

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitNotExpr" ):
                return visitor.visitNotExpr(self)
            else:
                return visitor.visitChildren(self)




    def notExpr(self):

        localctx = PolicyDSLParser.NotExprContext(self, self._ctx, self.state)
        self.enterRule(localctx, 6, self.RULE_notExpr)
        try:
            self.state = 42
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [PolicyDSLParser.NOT]:
                self.enterOuterAlt(localctx, 1)
                self.state = 39
                self.match(PolicyDSLParser.NOT)
                self.state = 40
                self.notExpr()
                pass
            elif token in [PolicyDSLParser.CGPA, PolicyDSLParser.SEMESTER, PolicyDSLParser.EXPERIENCE, PolicyDSLParser.SKILLS, PolicyDSLParser.LPAREN]:
                self.enterOuterAlt(localctx, 2)
                self.state = 41
                self.atom()
                pass
            else:
                raise NoViableAltException(self)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class AtomContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def LPAREN(self):
            return self.getToken(PolicyDSLParser.LPAREN, 0)

        def orExpr(self):
            return self.getTypedRuleContext(PolicyDSLParser.OrExprContext,0)


        def RPAREN(self):
            return self.getToken(PolicyDSLParser.RPAREN, 0)

        def comparison(self):
            return self.getTypedRuleContext(PolicyDSLParser.ComparisonContext,0)


        def skillsClause(self):
            return self.getTypedRuleContext(PolicyDSLParser.SkillsClauseContext,0)


        def getRuleIndex(self):
            return PolicyDSLParser.RULE_atom

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitAtom" ):
                return visitor.visitAtom(self)
            else:
                return visitor.visitChildren(self)




    def atom(self):

        localctx = PolicyDSLParser.AtomContext(self, self._ctx, self.state)
        self.enterRule(localctx, 8, self.RULE_atom)
        try:
            self.state = 50
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [PolicyDSLParser.LPAREN]:
                self.enterOuterAlt(localctx, 1)
                self.state = 44
                self.match(PolicyDSLParser.LPAREN)
                self.state = 45
                self.orExpr()
                self.state = 46
                self.match(PolicyDSLParser.RPAREN)
                pass
            elif token in [PolicyDSLParser.CGPA, PolicyDSLParser.SEMESTER, PolicyDSLParser.EXPERIENCE]:
                self.enterOuterAlt(localctx, 2)
                self.state = 48
                self.comparison()
                pass
            elif token in [PolicyDSLParser.SKILLS]:
                self.enterOuterAlt(localctx, 3)
                self.state = 49
                self.skillsClause()
                pass
            else:
                raise NoViableAltException(self)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ComparisonContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def numAttr(self):
            return self.getTypedRuleContext(PolicyDSLParser.NumAttrContext,0)


        def compOp(self):
            return self.getTypedRuleContext(PolicyDSLParser.CompOpContext,0)


        def NUMBER(self):
            return self.getToken(PolicyDSLParser.NUMBER, 0)

        def getRuleIndex(self):
            return PolicyDSLParser.RULE_comparison

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitComparison" ):
                return visitor.visitComparison(self)
            else:
                return visitor.visitChildren(self)




    def comparison(self):

        localctx = PolicyDSLParser.ComparisonContext(self, self._ctx, self.state)
        self.enterRule(localctx, 10, self.RULE_comparison)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 52
            self.numAttr()
            self.state = 53
            self.compOp()
            self.state = 54
            self.match(PolicyDSLParser.NUMBER)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class NumAttrContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def CGPA(self):
            return self.getToken(PolicyDSLParser.CGPA, 0)

        def SEMESTER(self):
            return self.getToken(PolicyDSLParser.SEMESTER, 0)

        def EXPERIENCE(self):
            return self.getToken(PolicyDSLParser.EXPERIENCE, 0)

        def getRuleIndex(self):
            return PolicyDSLParser.RULE_numAttr

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitNumAttr" ):
                return visitor.visitNumAttr(self)
            else:
                return visitor.visitChildren(self)




    def numAttr(self):

        localctx = PolicyDSLParser.NumAttrContext(self, self._ctx, self.state)
        self.enterRule(localctx, 12, self.RULE_numAttr)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 56
            _la = self._input.LA(1)
            if not((((_la) & ~0x3f) == 0 and ((1 << _la) & ((1 << PolicyDSLParser.CGPA) | (1 << PolicyDSLParser.SEMESTER) | (1 << PolicyDSLParser.EXPERIENCE))) != 0)):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class CompOpContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def GTE(self):
            return self.getToken(PolicyDSLParser.GTE, 0)

        def LTE(self):
            return self.getToken(PolicyDSLParser.LTE, 0)

        def EQ(self):
            return self.getToken(PolicyDSLParser.EQ, 0)

        def NEQ(self):
            return self.getToken(PolicyDSLParser.NEQ, 0)

        def GT(self):
            return self.getToken(PolicyDSLParser.GT, 0)

        def LT(self):
            return self.getToken(PolicyDSLParser.LT, 0)

        def getRuleIndex(self):
            return PolicyDSLParser.RULE_compOp

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitCompOp" ):
                return visitor.visitCompOp(self)
            else:
                return visitor.visitChildren(self)




    def compOp(self):

        localctx = PolicyDSLParser.CompOpContext(self, self._ctx, self.state)
        self.enterRule(localctx, 14, self.RULE_compOp)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 58
            _la = self._input.LA(1)
            if not((((_la) & ~0x3f) == 0 and ((1 << _la) & ((1 << PolicyDSLParser.GTE) | (1 << PolicyDSLParser.LTE) | (1 << PolicyDSLParser.EQ) | (1 << PolicyDSLParser.NEQ) | (1 << PolicyDSLParser.GT) | (1 << PolicyDSLParser.LT))) != 0)):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class SkillsClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def SKILLS(self):
            return self.getToken(PolicyDSLParser.SKILLS, 0)

        def CONTAINS(self):
            return self.getToken(PolicyDSLParser.CONTAINS, 0)

        def LPAREN(self):
            return self.getToken(PolicyDSLParser.LPAREN, 0)

        def stringList(self):
            return self.getTypedRuleContext(PolicyDSLParser.StringListContext,0)


        def RPAREN(self):
            return self.getToken(PolicyDSLParser.RPAREN, 0)

        def getRuleIndex(self):
            return PolicyDSLParser.RULE_skillsClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitSkillsClause" ):
                return visitor.visitSkillsClause(self)
            else:
                return visitor.visitChildren(self)




    def skillsClause(self):

        localctx = PolicyDSLParser.SkillsClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 16, self.RULE_skillsClause)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 60
            self.match(PolicyDSLParser.SKILLS)
            self.state = 61
            self.match(PolicyDSLParser.CONTAINS)
            self.state = 62
            self.match(PolicyDSLParser.LPAREN)
            self.state = 63
            self.stringList()
            self.state = 64
            self.match(PolicyDSLParser.RPAREN)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class StringListContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def STRING(self, i:int=None):
            if i is None:
                return self.getTokens(PolicyDSLParser.STRING)
            else:
                return self.getToken(PolicyDSLParser.STRING, i)

        def COMMA(self, i:int=None):
            if i is None:
                return self.getTokens(PolicyDSLParser.COMMA)
            else:
                return self.getToken(PolicyDSLParser.COMMA, i)

        def getRuleIndex(self):
            return PolicyDSLParser.RULE_stringList

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitStringList" ):
                return visitor.visitStringList(self)
            else:
                return visitor.visitChildren(self)




    def stringList(self):

        localctx = PolicyDSLParser.StringListContext(self, self._ctx, self.state)
        self.enterRule(localctx, 18, self.RULE_stringList)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 66
            self.match(PolicyDSLParser.STRING)
            self.state = 71
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==PolicyDSLParser.COMMA:
                self.state = 67
                self.match(PolicyDSLParser.COMMA)
                self.state = 68
                self.match(PolicyDSLParser.STRING)
                self.state = 73
                self._errHandler.sync(self)
                _la = self._input.LA(1)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx





