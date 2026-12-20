# Generated from dsl/PolicyDSL.g4 by ANTLR 4.9.3
from antlr4 import *
if __name__ is not None and "." in __name__:
    from .PolicyDSLParser import PolicyDSLParser
else:
    from PolicyDSLParser import PolicyDSLParser

# This class defines a complete generic visitor for a parse tree produced by PolicyDSLParser.

class PolicyDSLVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by PolicyDSLParser#policy.
    def visitPolicy(self, ctx:PolicyDSLParser.PolicyContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by PolicyDSLParser#orExpr.
    def visitOrExpr(self, ctx:PolicyDSLParser.OrExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by PolicyDSLParser#andExpr.
    def visitAndExpr(self, ctx:PolicyDSLParser.AndExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by PolicyDSLParser#notExpr.
    def visitNotExpr(self, ctx:PolicyDSLParser.NotExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by PolicyDSLParser#atom.
    def visitAtom(self, ctx:PolicyDSLParser.AtomContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by PolicyDSLParser#comparison.
    def visitComparison(self, ctx:PolicyDSLParser.ComparisonContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by PolicyDSLParser#numAttr.
    def visitNumAttr(self, ctx:PolicyDSLParser.NumAttrContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by PolicyDSLParser#compOp.
    def visitCompOp(self, ctx:PolicyDSLParser.CompOpContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by PolicyDSLParser#skillsClause.
    def visitSkillsClause(self, ctx:PolicyDSLParser.SkillsClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by PolicyDSLParser#stringList.
    def visitStringList(self, ctx:PolicyDSLParser.StringListContext):
        return self.visitChildren(ctx)



del PolicyDSLParser