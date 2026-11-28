"""18편: Top-N 쿼리, 계층형 질의, 셀프 조인."""
from sqld import show


def lines(out):
    return [l.split() for l in out.splitlines()[2:-1]]


def test_rownum_before_order_by_is_wrong(conn):
    # 급여가 가장 낮은 3명을 원했다
    wrong = show(conn, "SELECT ENAME, SAL FROM EMP WHERE ROWNUM <= 3 ORDER BY SAL", save_as="18_rownum_wrong")
    right = show(conn, """SELECT ENAME, SAL FROM (SELECT ENAME, SAL FROM EMP ORDER BY SAL, EMPNO)
                          WHERE ROWNUM <= 3""", save_as="18_rownum_right")
    assert [r[1] for r in lines(right)] == ["2800", "3000", "3000"]
    assert [r[1] for r in lines(wrong)] != ["2800", "3000", "3000"]   # 먼저 읽힌 3행을 정렬했을 뿐


def test_row_number_top_n(conn):
    out = show(conn, """SELECT ENAME, SAL FROM (
                            SELECT ENAME, SAL, ROW_NUMBER() OVER (ORDER BY SAL DESC) AS RN FROM EMP)
                        WHERE RN <= 3 ORDER BY RN""")
    assert [r[1] for r in lines(out)] == ["9000", "6000", "5500"]


def test_fetch_first_with_ties(conn):
    only = show(conn, "SELECT ENAME, SAL FROM EMP ORDER BY SAL FETCH FIRST 2 ROWS ONLY", save_as="18_fetch_only")
    ties = show(conn, "SELECT ENAME, SAL FROM EMP ORDER BY SAL FETCH FIRST 2 ROWS WITH TIES", save_as="18_fetch_ties")
    assert (len(lines(only)), len(lines(ties))) == (2, 4)


def test_offset_fetch_paging(conn):
    out = show(conn, "SELECT ENAME, SAL FROM EMP ORDER BY SAL DESC, EMPNO OFFSET 3 ROWS FETCH NEXT 2 ROWS ONLY",
               save_as="18_offset")
    assert [r[1] for r in lines(out)] == ["5000", "4500"]


def test_hierarchical_top_down(conn):
    out = show(conn, """SELECT LEVEL AS LV, LPAD(' ', (LEVEL - 1) * 2) || ENAME AS TREE, EMPNO, MGR,
                               CONNECT_BY_ISLEAF AS LEAF
                        FROM EMP START WITH MGR IS NULL CONNECT BY PRIOR EMPNO = MGR
                        ORDER SIBLINGS BY EMPNO""", save_as="18_tree")
    assert len(lines(out)) == 12


def test_sys_connect_by_path_and_root(conn):
    out = show(conn, """SELECT ENAME, SYS_CONNECT_BY_PATH(ENAME, '/') AS PATH, CONNECT_BY_ROOT ENAME AS ROOT
                        FROM EMP WHERE CONNECT_BY_ISLEAF = 1 AND DEPTNO = 10
                        START WITH MGR IS NULL CONNECT BY PRIOR EMPNO = MGR ORDER BY EMPNO""",
               save_as="18_path")
    assert lines(out)[0] == ["조파이", "/김대표/이개발/정코드/조파이", "김대표"]


def test_hierarchical_bottom_up(conn):
    out = show(conn, """SELECT LEVEL AS LV, ENAME, JOB FROM EMP
                        START WITH EMPNO = 1012 CONNECT BY PRIOR MGR = EMPNO""", save_as="18_bottom_up")
    assert [r[1] for r in lines(out)] == ["오신입", "강자바", "이개발", "김대표"]


def test_where_vs_start_with(conn):
    out = show(conn, """SELECT
        (SELECT COUNT(*) FROM EMP WHERE JOB <> 'MANAGER' START WITH MGR IS NULL CONNECT BY PRIOR EMPNO = MGR) AS WHERE_,
        (SELECT COUNT(*) FROM EMP START WITH MGR IS NULL CONNECT BY PRIOR EMPNO = MGR AND JOB <> 'MANAGER') AS CONNECT_COND
        FROM DUAL""", save_as="18_where_vs_connect")
    assert out.splitlines()[2].split() == ["9", "1"]


def test_self_join_two_levels(conn):
    show(conn, """SELECT E.ENAME AS EMP, M.ENAME AS MGR, MM.ENAME AS MGR_OF_MGR
                  FROM EMP E JOIN EMP M ON E.MGR = M.EMPNO LEFT JOIN EMP MM ON M.MGR = MM.EMPNO
                  WHERE E.DEPTNO = 10 ORDER BY E.EMPNO""", save_as="18_self_join")
