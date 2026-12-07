const dbName = process.env.MONGO_INITDB_DATABASE || "medical_db";
const collectionName = process.env.MONGO_COLLECTION || "patients";
const db = db.getSiblingDB(dbName);

const migrateUser = process.env.MONGO_MIGRATE_USER;
const migratePwd = process.env.MONGO_MIGRATE_PASSWORD;
const medecinUser = process.env.MONGO_MEDECIN_USER;
const medecinPwd = process.env.MONGO_MEDECIN_PASSWORD;
const infirmiereUser = process.env.MONGO_INFIRMIERE_USER;
const infirmierePwd = process.env.MONGO_INFIRMIERE_PASSWORD;

if (!migrateUser || !migratePwd || !medecinUser || !medecinPwd || !infirmiereUser || !infirmierePwd) {
  throw new Error("Toutes les variables utilisateurs et mots de passe doivent être définies.");
}

function ensureRole(roleName, actions) {
  if (!db.getRole(roleName, { showPrivileges: false })) {
    db.createRole({
      role: roleName,
      privileges: [
        {
          resource: { db: dbName, collection: collectionName },
          actions: actions
        }
      ],
      roles: []
    });
  }
}

function ensureUser(username, password, roleName) {
  if (!db.getUser(username)) {
    db.createUser({
      user: username,
      pwd: password,
      roles: [{ role: roleName, db: dbName }]
    });
  }
}

// Principe du moindre privilège
ensureRole("infirmiere", ["find", "update"]);
ensureRole("medecin", ["find", "insert", "update"]);
ensureRole("migrate_role", ["find", "insert", "update", "createIndex"]);

ensureUser(infirmiereUser, infirmierePwd, "infirmiere");
ensureUser(medecinUser, medecinPwd, "medecin");
ensureUser(migrateUser, migratePwd, "migrate_role");