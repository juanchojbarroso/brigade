type Session = typeof import("./session.web");

function loadSession(): Session {
  let session: Session | undefined;
  jest.isolateModules(() => {
    session = jest.requireActual<Session>("./session.web");
  });
  return session as Session;
}

function spyStorage(): Storage {
  return {
    getItem: jest.fn(),
    setItem: jest.fn(),
    removeItem: jest.fn(),
    clear: jest.fn(),
    key: jest.fn(),
    length: 0,
  };
}

describe("web session", () => {
  it("reads back the token I saved, so the picked worker stays signed in while the page is open", async () => {
    // Arrange
    const session = loadSession();
    await session.saveToken("demo-token");

    // Act
    const token = await session.readToken();

    // Assert
    expect(token).toBe("demo-token");
  });

  it("forgets the token when I switch user, so the next worker starts signed out", async () => {
    // Arrange
    const session = loadSession();
    await session.saveToken("demo-token");
    await session.clearToken();

    // Act
    const token = await session.readToken();

    // Assert
    expect(token).toBeUndefined();
  });

  it("starts empty after a reload, so a demo token never outlives the page", async () => {
    // Arrange
    await loadSession().saveToken("demo-token");

    // Act
    const token = await loadSession().readToken();

    // Assert
    expect(token).toBeUndefined();
  });

  it("never writes the token to browser storage, because script-readable storage is forbidden for tokens (X-SEC-04)", async () => {
    // Arrange
    const localStorage = spyStorage();
    const sessionStorage = spyStorage();
    Object.assign(globalThis, { localStorage, sessionStorage });
    const session = loadSession();

    // Act
    await session.saveToken("demo-token");

    // Assert
    expect(localStorage.setItem).not.toHaveBeenCalled();
    expect(sessionStorage.setItem).not.toHaveBeenCalled();
  });
});
