--
-- PostgreSQL database dump
--

\restrict vQ1bVjUbZdgHABMjTgkwyM13TPiQ8ydwuOYvqHl7OryA1PkqaP0uzFzM7XsttaR

-- Dumped from database version 16.16 (Debian 16.16-1.pgdg13+1)
-- Dumped by pg_dump version 16.16 (Debian 16.16-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: vector; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;


--
-- Name: EXTENSION vector; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION vector IS 'vector data type and ivfflat and hnsw access methods';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: spendguard
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


ALTER TABLE public.alembic_version OWNER TO spendguard;

--
-- Name: audit_log; Type: TABLE; Schema: public; Owner: spendguard
--

CREATE TABLE public.audit_log (
    audit_id integer NOT NULL,
    user_id integer NOT NULL,
    entity_type character varying(50) NOT NULL,
    entity_id integer NOT NULL,
    action character varying(100) NOT NULL,
    old_value jsonb,
    new_value jsonb,
    created_at timestamp without time zone NOT NULL
);


ALTER TABLE public.audit_log OWNER TO spendguard;

--
-- Name: audit_log_audit_id_seq; Type: SEQUENCE; Schema: public; Owner: spendguard
--

CREATE SEQUENCE public.audit_log_audit_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.audit_log_audit_id_seq OWNER TO spendguard;

--
-- Name: audit_log_audit_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: spendguard
--

ALTER SEQUENCE public.audit_log_audit_id_seq OWNED BY public.audit_log.audit_id;


--
-- Name: claim_lines; Type: TABLE; Schema: public; Owner: spendguard
--

CREATE TABLE public.claim_lines (
    line_id integer NOT NULL,
    claim_id integer NOT NULL,
    merchant character varying(150) NOT NULL,
    category character varying(50) NOT NULL,
    amount numeric(12,2) NOT NULL,
    currency character varying(3) NOT NULL,
    receipt_hash character varying(128) NOT NULL,
    CONSTRAINT check_positive_amount CHECK ((amount > (0)::numeric))
);


ALTER TABLE public.claim_lines OWNER TO spendguard;

--
-- Name: claim_lines_line_id_seq; Type: SEQUENCE; Schema: public; Owner: spendguard
--

CREATE SEQUENCE public.claim_lines_line_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.claim_lines_line_id_seq OWNER TO spendguard;

--
-- Name: claim_lines_line_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: spendguard
--

ALTER SEQUENCE public.claim_lines_line_id_seq OWNED BY public.claim_lines.line_id;


--
-- Name: claims; Type: TABLE; Schema: public; Owner: spendguard
--

CREATE TABLE public.claims (
    claim_id integer NOT NULL,
    employee_id integer NOT NULL,
    claim_date date NOT NULL,
    submission_date date NOT NULL,
    status character varying(30) NOT NULL
);


ALTER TABLE public.claims OWNER TO spendguard;

--
-- Name: claims_claim_id_seq; Type: SEQUENCE; Schema: public; Owner: spendguard
--

CREATE SEQUENCE public.claims_claim_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.claims_claim_id_seq OWNER TO spendguard;

--
-- Name: claims_claim_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: spendguard
--

ALTER SEQUENCE public.claims_claim_id_seq OWNED BY public.claims.claim_id;


--
-- Name: employees; Type: TABLE; Schema: public; Owner: spendguard
--

CREATE TABLE public.employees (
    employee_id integer NOT NULL,
    name character varying(100) NOT NULL,
    grade character varying(20) NOT NULL,
    department character varying(50) NOT NULL,
    city_tier character varying(20) NOT NULL,
    is_active boolean DEFAULT true NOT NULL
);


ALTER TABLE public.employees OWNER TO spendguard;

--
-- Name: employees_employee_id_seq; Type: SEQUENCE; Schema: public; Owner: spendguard
--

CREATE SEQUENCE public.employees_employee_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.employees_employee_id_seq OWNER TO spendguard;

--
-- Name: employees_employee_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: spendguard
--

ALTER SEQUENCE public.employees_employee_id_seq OWNED BY public.employees.employee_id;


--
-- Name: flags; Type: TABLE; Schema: public; Owner: spendguard
--

CREATE TABLE public.flags (
    flag_id integer NOT NULL,
    claim_id integer NOT NULL,
    rule_code character varying(50) NOT NULL,
    severity character varying(20) NOT NULL,
    score double precision NOT NULL,
    status character varying(30) NOT NULL,
    explanation text NOT NULL
);


ALTER TABLE public.flags OWNER TO spendguard;

--
-- Name: flags_flag_id_seq; Type: SEQUENCE; Schema: public; Owner: spendguard
--

CREATE SEQUENCE public.flags_flag_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.flags_flag_id_seq OWNER TO spendguard;

--
-- Name: flags_flag_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: spendguard
--

ALTER SEQUENCE public.flags_flag_id_seq OWNED BY public.flags.flag_id;


--
-- Name: resolutions; Type: TABLE; Schema: public; Owner: spendguard
--

CREATE TABLE public.resolutions (
    resolution_id integer NOT NULL,
    flag_id integer NOT NULL,
    recommended_action character varying(50) NOT NULL,
    status character varying(30) NOT NULL,
    draft_reason text NOT NULL,
    created_at timestamp without time zone NOT NULL,
    created_by integer,
    approved_by integer
);


ALTER TABLE public.resolutions OWNER TO spendguard;

--
-- Name: resolutions_resolution_id_seq; Type: SEQUENCE; Schema: public; Owner: spendguard
--

CREATE SEQUENCE public.resolutions_resolution_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.resolutions_resolution_id_seq OWNER TO spendguard;

--
-- Name: resolutions_resolution_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: spendguard
--

ALTER SEQUENCE public.resolutions_resolution_id_seq OWNED BY public.resolutions.resolution_id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: spendguard
--

CREATE TABLE public.users (
    user_id integer NOT NULL,
    username character varying(100) NOT NULL,
    password_hash character varying(255) NOT NULL,
    role character varying(20) NOT NULL,
    CONSTRAINT check_valid_user_role CHECK (((role)::text = ANY ((ARRAY['USER'::character varying, 'APPROVER'::character varying])::text[])))
);


ALTER TABLE public.users OWNER TO spendguard;

--
-- Name: users_user_id_seq; Type: SEQUENCE; Schema: public; Owner: spendguard
--

CREATE SEQUENCE public.users_user_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.users_user_id_seq OWNER TO spendguard;

--
-- Name: users_user_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: spendguard
--

ALTER SEQUENCE public.users_user_id_seq OWNED BY public.users.user_id;


--
-- Name: audit_log audit_id; Type: DEFAULT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.audit_log ALTER COLUMN audit_id SET DEFAULT nextval('public.audit_log_audit_id_seq'::regclass);


--
-- Name: claim_lines line_id; Type: DEFAULT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.claim_lines ALTER COLUMN line_id SET DEFAULT nextval('public.claim_lines_line_id_seq'::regclass);


--
-- Name: claims claim_id; Type: DEFAULT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.claims ALTER COLUMN claim_id SET DEFAULT nextval('public.claims_claim_id_seq'::regclass);


--
-- Name: employees employee_id; Type: DEFAULT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.employees ALTER COLUMN employee_id SET DEFAULT nextval('public.employees_employee_id_seq'::regclass);


--
-- Name: flags flag_id; Type: DEFAULT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.flags ALTER COLUMN flag_id SET DEFAULT nextval('public.flags_flag_id_seq'::regclass);


--
-- Name: resolutions resolution_id; Type: DEFAULT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.resolutions ALTER COLUMN resolution_id SET DEFAULT nextval('public.resolutions_resolution_id_seq'::regclass);


--
-- Name: users user_id; Type: DEFAULT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.users ALTER COLUMN user_id SET DEFAULT nextval('public.users_user_id_seq'::regclass);


--
-- Data for Name: alembic_version; Type: TABLE DATA; Schema: public; Owner: spendguard
--

COPY public.alembic_version (version_num) FROM stdin;
2094177ee800
\.


--
-- Data for Name: audit_log; Type: TABLE DATA; Schema: public; Owner: spendguard
--

COPY public.audit_log (audit_id, user_id, entity_type, entity_id, action, old_value, new_value, created_at) FROM stdin;
\.


--
-- Data for Name: claim_lines; Type: TABLE DATA; Schema: public; Owner: spendguard
--

COPY public.claim_lines (line_id, claim_id, merchant, category, amount, currency, receipt_hash) FROM stdin;
1	3	Taj Hotel	Hotel	8500.00	INR	test_receipt_001
2	10001	Hotel Sunrise	Hotel	5000.00	INR	receipt_test_10001
3	10002	Air India	Flight	7500.00	INR	receipt_test_10002
4	10003	Uber	Transport	850.00	INR	receipt_test_10003
5	10004	Hotel Grand	Hotel	9000.00	INR	receipt_test_10004
6	10005	Restaurant ABC	Food	1200.00	INR	receipt_test_10005
\.


--
-- Data for Name: claims; Type: TABLE DATA; Schema: public; Owner: spendguard
--

COPY public.claims (claim_id, employee_id, claim_date, submission_date, status) FROM stdin;
3	5	2026-12-10	2026-12-10	SUBMITTED
10001	5	2026-11-10	2026-11-12	SUBMITTED
10002	3	2026-11-11	2026-11-12	SUBMITTED
10003	8	2026-11-12	2026-11-13	SUBMITTED
10004	10	2026-11-13	2026-11-14	SUBMITTED
10005	15	2026-11-14	2026-11-15	SUBMITTED
\.


--
-- Data for Name: employees; Type: TABLE DATA; Schema: public; Owner: spendguard
--

COPY public.employees (employee_id, name, grade, department, city_tier, is_active) FROM stdin;
5	Cristian Santos	G5	Sales	TIER_1	t
6	Connie Lawrence	G1	Engineering	TIER_1	t
7	Abigail Shaffer	G2	Marketing	TIER_3	t
8	Gina Moore	G1	Marketing	TIER_1	t
1	Allison Hill	G6	Engineering	TIER_1	t
2	Noah Rhodes	G6	HR	TIER_1	t
3	Angie Henderson	G2	Finance	TIER_3	t
4	Daniel Wagner	G1	Marketing	TIER_1	t
9	Gabrielle Davis	G6	Marketing	TIER_2	t
10	Ryan Munoz	G2	Sales	TIER_3	t
11	Monica Herrera	G3	Engineering	TIER_1	t
12	Jamie Arnold	G6	Sales	TIER_2	t
13	Lisa Hensley	G3	Finance	TIER_1	t
14	Michele Williams	G3	Engineering	TIER_1	t
15	Dylan Miller	G4	Engineering	TIER_2	t
16	Brian Ramirez	G3	Marketing	TIER_2	t
17	Holly Wood	G1	Sales	TIER_3	t
18	Derek Zuniga	G1	Sales	TIER_1	t
19	Lisa Jackson	G5	HR	TIER_3	t
20	Carla Gray	G5	HR	TIER_3	t
21	Margaret Hawkins DDS	G2	Engineering	TIER_1	t
22	Patty Perez	G6	Finance	TIER_2	t
23	Ethan Adams	G1	Finance	TIER_1	t
24	Tommy Walter	G4	HR	TIER_2	t
25	Matthew Foster	G6	HR	TIER_1	t
26	Judy Baker	G3	HR	TIER_1	t
27	Justin Baker	G6	HR	TIER_3	t
28	Stephanie Ross	G6	Engineering	TIER_3	t
29	Zachary Hicks	G6	Finance	TIER_3	t
30	Anthony Rodriguez	G6	Finance	TIER_1	t
31	Rebecca Henderson	G4	Sales	TIER_2	t
32	James Ferrell	G6	Marketing	TIER_1	t
33	Tricia Valencia	G6	HR	TIER_1	t
34	Nathan Maldonado	G2	Engineering	TIER_2	t
35	Debra Davidson	G4	HR	TIER_1	t
36	Jeffrey Chavez	G2	Marketing	TIER_3	t
37	Sherri Baker	G3	Finance	TIER_3	t
38	Cassandra Gaines	G4	Sales	TIER_3	t
39	Elizabeth Fowler	G4	Finance	TIER_2	t
40	Brittany Farmer	G2	Finance	TIER_3	t
41	Paula Moreno	G5	Marketing	TIER_2	t
42	Fred Smith	G6	Marketing	TIER_2	t
43	Sherry Decker	G5	Sales	TIER_2	t
44	Anthony Humphrey	G2	Finance	TIER_3	t
45	Angelica Tucker	G4	Engineering	TIER_1	t
46	Philip Cannon	G1	Finance	TIER_3	t
47	John Pierce	G2	Sales	TIER_3	t
48	Shane Henderson	G1	Sales	TIER_2	t
49	Joshua Blair	G5	Sales	TIER_3	t
50	Eric Carney	G3	Marketing	TIER_1	t
51	Jessica Holmes	G6	Engineering	TIER_3	t
52	Danny Morgan	G5	HR	TIER_3	t
53	Crystal Robinson	G3	Engineering	TIER_2	t
54	Mark Perez	G4	Finance	TIER_2	t
55	Shannon Jones	G1	HR	TIER_3	t
56	Michael Lewis	G2	Marketing	TIER_1	t
57	Timothy Duncan	G6	HR	TIER_3	t
58	Richard Aguirre	G5	Marketing	TIER_1	t
59	Brent Jordan	G2	HR	TIER_1	t
60	John Daniel	G5	Marketing	TIER_1	t
61	Victoria Garcia	G5	HR	TIER_2	t
62	Gerald Hensley	G1	Engineering	TIER_2	t
63	Connor West	G3	Finance	TIER_1	t
64	Donald Wright	G2	Marketing	TIER_1	t
65	Jessica Callahan	G1	Sales	TIER_1	t
66	Amber Kidd	G5	Finance	TIER_1	t
67	Tracy House	G6	Sales	TIER_3	t
68	Carol Tucker	G2	HR	TIER_3	t
69	James Brown	G5	Sales	TIER_1	t
70	William Baker	G5	Finance	TIER_3	t
71	Jordan Henderson	G3	Sales	TIER_3	t
72	Whitney Peters	G6	HR	TIER_2	t
73	Brittney Phillips	G5	Sales	TIER_1	t
74	Lauren Daniels	G2	Finance	TIER_1	t
75	Amy Silva	G3	Engineering	TIER_3	t
76	Sarah Moore	G5	Finance	TIER_3	t
77	Angela Lopez	G2	Engineering	TIER_1	t
78	Megan Young	G6	Engineering	TIER_1	t
79	Steve Sanchez	G1	Engineering	TIER_2	t
80	Lisa Barnes	G1	Marketing	TIER_1	t
81	Kelly Donovan	G3	Sales	TIER_1	t
82	Mike Allen	G5	Finance	TIER_3	t
83	Michael Evans	G5	Marketing	TIER_2	t
84	Paul Jones	G2	Sales	TIER_2	t
85	Zachary Ferrell	G2	Engineering	TIER_1	t
86	Daniel Baker	G6	Sales	TIER_2	t
87	Shirley Suarez	G4	Sales	TIER_2	t
88	Christopher Bass	G6	Engineering	TIER_3	t
89	Lisa Archer	G6	Engineering	TIER_1	t
90	Aimee Montoya	G4	HR	TIER_1	t
91	Matthew Mcmillan	G2	Finance	TIER_1	t
92	Brian Rodriguez	G5	Sales	TIER_1	t
93	Denise Jacobs	G4	Finance	TIER_2	t
94	Christina Walters	G4	Finance	TIER_1	t
95	John Whitehead	G4	Marketing	TIER_1	t
96	Anna Henderson	G1	Marketing	TIER_1	t
97	Aaron Wise	G1	Finance	TIER_1	t
98	Deborah Figueroa	G4	Sales	TIER_2	t
99	Jessica Smith	G2	Sales	TIER_1	t
100	Stephen Mckee	G2	Sales	TIER_1	t
\.


--
-- Data for Name: flags; Type: TABLE DATA; Schema: public; Owner: spendguard
--

COPY public.flags (flag_id, claim_id, rule_code, severity, score, status, explanation) FROM stdin;
\.


--
-- Data for Name: resolutions; Type: TABLE DATA; Schema: public; Owner: spendguard
--

COPY public.resolutions (resolution_id, flag_id, recommended_action, status, draft_reason, created_at, created_by, approved_by) FROM stdin;
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: spendguard
--

COPY public.users (user_id, username, password_hash, role) FROM stdin;
1	user	$2b$12$BPK6LCiNRsFzqTvH1cZrceRq.yKSzX7vJx2mYGm1ygcQqe1Kf3E5W	USER
2	approver	$2b$12$XOJ1ZO61QWg9X0SuWKi/vu.CLDwdHlE9vIuFoMrl1u.0yXGI9w0J.	APPROVER
\.


--
-- Name: audit_log_audit_id_seq; Type: SEQUENCE SET; Schema: public; Owner: spendguard
--

SELECT pg_catalog.setval('public.audit_log_audit_id_seq', 1, false);


--
-- Name: claim_lines_line_id_seq; Type: SEQUENCE SET; Schema: public; Owner: spendguard
--

SELECT pg_catalog.setval('public.claim_lines_line_id_seq', 6, true);


--
-- Name: claims_claim_id_seq; Type: SEQUENCE SET; Schema: public; Owner: spendguard
--

SELECT pg_catalog.setval('public.claims_claim_id_seq', 3, true);


--
-- Name: employees_employee_id_seq; Type: SEQUENCE SET; Schema: public; Owner: spendguard
--

SELECT pg_catalog.setval('public.employees_employee_id_seq', 8, true);


--
-- Name: flags_flag_id_seq; Type: SEQUENCE SET; Schema: public; Owner: spendguard
--

SELECT pg_catalog.setval('public.flags_flag_id_seq', 1, false);


--
-- Name: resolutions_resolution_id_seq; Type: SEQUENCE SET; Schema: public; Owner: spendguard
--

SELECT pg_catalog.setval('public.resolutions_resolution_id_seq', 1, false);


--
-- Name: users_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: spendguard
--

SELECT pg_catalog.setval('public.users_user_id_seq', 2, true);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: audit_log audit_log_pkey; Type: CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.audit_log
    ADD CONSTRAINT audit_log_pkey PRIMARY KEY (audit_id);


--
-- Name: claim_lines claim_lines_pkey; Type: CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.claim_lines
    ADD CONSTRAINT claim_lines_pkey PRIMARY KEY (line_id);


--
-- Name: claims claims_pkey; Type: CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.claims
    ADD CONSTRAINT claims_pkey PRIMARY KEY (claim_id);


--
-- Name: employees employees_pkey; Type: CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_pkey PRIMARY KEY (employee_id);


--
-- Name: flags flags_pkey; Type: CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.flags
    ADD CONSTRAINT flags_pkey PRIMARY KEY (flag_id);


--
-- Name: resolutions resolutions_pkey; Type: CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.resolutions
    ADD CONSTRAINT resolutions_pkey PRIMARY KEY (resolution_id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (user_id);


--
-- Name: users users_username_key; Type: CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_username_key UNIQUE (username);


--
-- Name: ix_audit_log_audit_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_audit_log_audit_id ON public.audit_log USING btree (audit_id);


--
-- Name: ix_audit_log_user_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_audit_log_user_id ON public.audit_log USING btree (user_id);


--
-- Name: ix_claim_lines_category; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_claim_lines_category ON public.claim_lines USING btree (category);


--
-- Name: ix_claim_lines_claim_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_claim_lines_claim_id ON public.claim_lines USING btree (claim_id);


--
-- Name: ix_claim_lines_line_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_claim_lines_line_id ON public.claim_lines USING btree (line_id);


--
-- Name: ix_claim_lines_receipt_hash; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_claim_lines_receipt_hash ON public.claim_lines USING btree (receipt_hash);


--
-- Name: ix_claims_claim_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_claims_claim_id ON public.claims USING btree (claim_id);


--
-- Name: ix_claims_employee_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_claims_employee_id ON public.claims USING btree (employee_id);


--
-- Name: ix_employees_department; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_employees_department ON public.employees USING btree (department);


--
-- Name: ix_employees_employee_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_employees_employee_id ON public.employees USING btree (employee_id);


--
-- Name: ix_flags_claim_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_flags_claim_id ON public.flags USING btree (claim_id);


--
-- Name: ix_flags_flag_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_flags_flag_id ON public.flags USING btree (flag_id);


--
-- Name: ix_flags_rule_code; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_flags_rule_code ON public.flags USING btree (rule_code);


--
-- Name: ix_flags_status; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_flags_status ON public.flags USING btree (status);


--
-- Name: ix_resolutions_flag_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_resolutions_flag_id ON public.resolutions USING btree (flag_id);


--
-- Name: ix_resolutions_resolution_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_resolutions_resolution_id ON public.resolutions USING btree (resolution_id);


--
-- Name: ix_users_user_id; Type: INDEX; Schema: public; Owner: spendguard
--

CREATE INDEX ix_users_user_id ON public.users USING btree (user_id);


--
-- Name: audit_log audit_log_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.audit_log
    ADD CONSTRAINT audit_log_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: claim_lines claim_lines_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.claim_lines
    ADD CONSTRAINT claim_lines_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(claim_id);


--
-- Name: claims claims_employee_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.claims
    ADD CONSTRAINT claims_employee_id_fkey FOREIGN KEY (employee_id) REFERENCES public.employees(employee_id);


--
-- Name: flags flags_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.flags
    ADD CONSTRAINT flags_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(claim_id);


--
-- Name: resolutions resolutions_approved_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.resolutions
    ADD CONSTRAINT resolutions_approved_by_fkey FOREIGN KEY (approved_by) REFERENCES public.users(user_id);


--
-- Name: resolutions resolutions_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.resolutions
    ADD CONSTRAINT resolutions_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(user_id);


--
-- Name: resolutions resolutions_flag_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: spendguard
--

ALTER TABLE ONLY public.resolutions
    ADD CONSTRAINT resolutions_flag_id_fkey FOREIGN KEY (flag_id) REFERENCES public.flags(flag_id);


--
-- PostgreSQL database dump complete
--

\unrestrict vQ1bVjUbZdgHABMjTgkwyM13TPiQ8ydwuOYvqHl7OryA1PkqaP0uzFzM7XsttaR

