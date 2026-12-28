CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT NOT NULL);

INSERT INTO tasks (title) VALUES ('Primeira tarefa');

SELECT id, title FROM tasks;
