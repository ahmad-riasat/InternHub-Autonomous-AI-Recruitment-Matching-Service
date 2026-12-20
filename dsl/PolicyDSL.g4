grammar PolicyDSL;

// ============================================================================
// InternHub Internship Eligibility Policy Grammar (ANTLR 4)
// Example:
//   (CGPA >= 3.2 AND SEMESTER >= 6) OR (EXPERIENCE >= 6 AND SKILLS CONTAINS ("Python", "Docker"))
// ============================================================================

// Parser Rules (lowercase)
// EOF forces parsing of the entire input so trailing garbage is rejected.
policy
    : orExpr EOF
    ;

// Explicit precedence from lowest to highest: OR < AND < NOT < parentheses/atoms
orExpr
    : andExpr (OR andExpr)*
    ;

andExpr
    : notExpr (AND notExpr)*
    ;

notExpr
    : NOT notExpr
    | atom
    ;

atom
    : LPAREN orExpr RPAREN
    | comparison
    | skillsClause
    ;

comparison
    : numAttr compOp NUMBER
    ;

numAttr
    : CGPA
    | SEMESTER
    | EXPERIENCE
    ;

compOp
    : GTE
    | LTE
    | EQ
    | NEQ
    | GT
    | LT
    ;

skillsClause
    : SKILLS CONTAINS LPAREN stringList RPAREN
    ;

stringList
    : STRING (COMMA STRING)*
    ;

// Lexer Rules (UPPERCASE) — case-insensitive keywords
CGPA       : C G P A ;
SEMESTER   : S E M E S T E R ;
EXPERIENCE : E X P E R I E N C E ;
SKILLS     : S K I L L S ;
CONTAINS   : C O N T A I N S ;
AND        : A N D ;
OR         : O R ;
NOT        : N O T ;

// Operators & punctuation
GTE    : '>=' ;
LTE    : '<=' ;
EQ     : '==' ;
NEQ    : '!=' ;
GT     : '>' ;
LT     : '<' ;
LPAREN : '(' ;
RPAREN : ')' ;
COMMA  : ',' ;

// Literals
NUMBER : [0-9]+ ('.' [0-9]+)? ;
STRING : '"' (~["\\\r\n] | '\\' .)* '"' ;

// Skip whitespace
WS : [ \t\r\n]+ -> skip ;

// Case-insensitive character fragments
fragment A : [aA] ;
fragment C : [cC] ;
fragment D : [dD] ;
fragment E : [eE] ;
fragment G : [gG] ;
fragment I : [iI] ;
fragment K : [kK] ;
fragment L : [lL] ;
fragment M : [mM] ;
fragment N : [nN] ;
fragment O : [oO] ;
fragment P : [pP] ;
fragment R : [rR] ;
fragment S : [sS] ;
fragment T : [tT] ;
fragment X : [xX] ;
