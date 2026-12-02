import React, { useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Archive,
  Bookmark,
  BookOpen,
  Clock3,
  Download,
  FolderOpen,
  Heart,
  HelpCircle,
  Library,
  Menu,
  Plus,
  X,
} from "lucide-react";
import { request } from "./shared/transport";
import {
  Action,
  Blank,
  Busy,
  Modal,
  Notification,
  Problem,
} from "./shared/Elements";
import Browse from "./catalog/Browse";
import TitlePage from "./catalog/TitlePage";
import EditTitle from "./catalog/EditTitle";
import EditCollection from "./catalog/EditCollection";
import { Activity, CollectionIndex, CopyShelves } from "./catalog/Workspace";
import "./theme.css";

function useLocation() {
  const read = () => window.location.hash.slice(1) || "/library";
  const [location, setLocation] = useState(read);
  useEffect(() => {
    const listener = () => {
      setLocation(read());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", listener);
    return () => window.removeEventListener("hashchange", listener);
  }, []);
  return [
    location,
    (path) => {
      window.location.hash = path;
    },
  ];
}

function LibraryHelp({ close }) {
  return (
    <Modal heading="A library of your own" close={close}>
      <div className="lib-modal-body library-help">
        <p>
          Personal Lib keeps books, films, series, music, and games together in
          a local catalog.
        </p>
        <h3>Titles and copies</h3>
        <p>
          A title holds its creators, media details, notes, and status. Each
          owned copy has its own format, location, condition, and local
          reference.
        </p>
        <h3>Collections</h3>
        <p>
          Curate groups of titles across media types. The same title can appear
          in several collections.
        </p>
        <h3>Your data</h3>
        <p>
          JSON exports include catalog details, owned copies, and collections.
          CSV is a flat catalog summary. The included README documents CLI
          imports, validation, and reports.
        </p>
        <div className="help-exports">
          <a className="lib-action" href="/api/export" download>
            <Download size={16} />
            Export JSON
          </a>
          <a className="lib-action" href="/api/export?format=csv" download>
            <Download size={16} />
            Export CSV
          </a>
        </div>
        <p className="lib-muted">
          Cover illustrations are local placeholders. Demo titles, creators, and
          copy records are fictional.
        </p>
      </div>
    </Modal>
  );
}

function App() {
  const [location, navigate] = useLocation();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [editingTitle, setEditingTitle] = useState(null);
  const [editingCollection, setEditingCollection] = useState(null);
  const [help, setHelp] = useState(false);
  const [sidebar, setSidebar] = useState(false);
  const [revision, setRevision] = useState(0);
  const load = useCallback(async () => {
    const response = await request("/session");
    setData(response);
    setRevision((value) => value + 1);
    return response;
  }, []);
  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [load]);
  useEffect(() => {
    setSidebar(false);
  }, [location]);
  async function mutate(path, method, body, success, localError) {
    if (busy) return null;
    setBusy(true);
    setError("");
    let response;
    try {
      response = await request(path, method, body);
    } catch (e) {
      (localError || setError)(e.message);
      setBusy(false);
      return null;
    }
    try {
      await load();
    } catch {
      setError(
        "Your change was saved. Reload the page to refresh the collection.",
      );
    }
    setNotice(success);
    setBusy(false);
    return response;
  }
  function newTitle(wishlist = false) {
    setEditingTitle({ wishlist });
  }
  const collectionId = location.startsWith("/collection/")
    ? Number(location.split("/")[2])
    : null;
  const collection = data?.collections.find((c) => c.id === collectionId);
  const titleId = location.startsWith("/title/")
    ? Number(location.split("/")[2])
    : null;
  const title = data?.titles.find((t) => t.id === titleId);
  let page;
  if (!data)
    page = error ? (
      <div className="lib-startup">
        <Problem message={error} />
        <Action
          onClick={() => {
            setError("");
            load().catch((e) => setError(e.message));
          }}
        >
          Try again
        </Action>
      </div>
    ) : (
      <Busy />
    );
  else if (titleId !== null)
    page = title ? (
      <TitlePage
        key={titleId}
        item={title}
        data={data}
        mutate={mutate}
        busy={busy}
        edit={setEditingTitle}
        navigate={navigate}
      />
    ) : (
      <Blank
        heading="Title not found"
        action={
          <a className="lib-action" href="#/library">
            Back to library
          </a>
        }
      >
        The title may have been removed.
      </Blank>
    );
  else if (location === "/collections")
    page = (
      <CollectionIndex
        data={data}
        edit={setEditingCollection}
        mutate={mutate}
        busy={busy}
      />
    );
  else if (location === "/copies") page = <CopyShelves data={data} />;
  else if (location === "/activity") page = <Activity revision={revision} />;
  else if (collectionId !== null && !collection)
    page = (
      <Blank heading="Collection not found">
        Choose another collection from your shelves.
      </Blank>
    );
  else
    page = (
      <Browse
        key={location}
        data={data}
        mode={
          location === "/favorites"
            ? "favorites"
            : location === "/wishlist"
              ? "wishlist"
              : "all"
        }
        collection={collection}
        mutate={mutate}
        busy={busy}
        newTitle={newTitle}
        editCollection={setEditingCollection}
      />
    );
  const navItems = [
    {
      route: "/library",
      title: "All titles",
      icon: Library,
      count: data?.statistics.titles,
    },
    {
      route: "/favorites",
      title: "Favourites",
      icon: Heart,
      count: data?.statistics.favorites,
    },
    {
      route: "/wishlist",
      title: "Wishlist",
      icon: Bookmark,
      count: data?.statistics.wishlist,
    },
    {
      route: "/copies",
      title: "Owned copies",
      icon: Archive,
      count: data?.statistics.copies,
    },
    { route: "/activity", title: "Recent activity", icon: Clock3 },
  ];
  return (
    <div className="library-app">
      <button
        className={`sidebar-backdrop ${sidebar ? "visible" : ""}`}
        aria-label="Close navigation"
        onClick={() => setSidebar(false)}
        hidden={!sidebar}
      />
      <aside className={`library-sidebar ${sidebar ? "open" : ""}`}>
        <a className="library-wordmark" href="#/library">
          <span className="wordmark-symbol">
            <BookOpen size={24} strokeWidth={1.5} />
          </span>
          <span>
            personal<span>lib.</span>
          </span>
        </a>
        <p className="sidebar-caption">A HOME FOR YOUR DISCOVERIES</p>
        <nav className="library-navigation" aria-label="Library navigation">
          {navItems.map(({ route, title, icon: Icon, count }) => (
            <a
              key={route}
              href={`#${route}`}
              className={location === route ? "current" : ""}
              aria-current={location === route ? "page" : undefined}
            >
              <Icon size={18} />
              <span>{title}</span>
              {count !== undefined && <small>{count}</small>}
            </a>
          ))}
        </nav>
        <div className="collection-nav-heading">
          <a href="#/collections">YOUR COLLECTIONS</a>
          <button
            aria-label="New collection"
            onClick={() => setEditingCollection({})}
          >
            <Plus size={16} />
          </button>
        </div>
        <nav className="collection-navigation" aria-label="Collections">
          {data?.collections.map((c) => (
            <a
              href={`#/collection/${c.id}`}
              key={c.id}
              className={collectionId === c.id ? "current" : ""}
            >
              <span className={`collection-color palette-${c.color}`} />
              <span>{c.name}</span>
              <small>{c.size}</small>
            </a>
          ))}
          {data && !data.collections.length && <p>No collections yet.</p>}
        </nav>
        <a className="browse-collections" href="#/collections">
          <FolderOpen size={15} />
          Browse collections
        </a>
        <div className="library-sidebar-bottom">
          <button onClick={() => setHelp(true)}>
            <HelpCircle size={16} />
            About your library
          </button>
          <a href="/api/export" download>
            <Download size={16} />
            Export library
          </a>
          {data?.demo && (
            <span className="fiction-label">Fictional demo collection</span>
          )}
          <p>Saved in your local library database.</p>
        </div>
      </aside>
      <div className="library-content">
        <header className="library-topbar">
          <button
            className="mobile-menu"
            onClick={() => setSidebar((value) => !value)}
            aria-expanded={sidebar}
            aria-label="Toggle navigation"
          >
            <Menu size={21} />
          </button>
          <span>
            PERSONAL LIBRARY<span className="breadcrumb-separator">/</span>
            {title
              ? "Title details"
              : collection?.name ||
                (location === "/collections"
                  ? "Collections"
                  : location === "/copies"
                    ? "Owned copies"
                    : location === "/activity"
                      ? "Activity"
                      : "Catalog")}
          </span>
          <span className="private-label">Yours to curate.</span>
        </header>
        <main className="library-main">
          {data && <Problem message={error} />}
          {page}
        </main>
        <footer className="library-footer">
          <span>Every shelf tells a story.</span>
          <span>Personal Lib</span>
        </footer>
      </div>
      <Notification message={notice} close={() => setNotice("")} />
      {editingTitle && data && (
        <EditTitle
          key={editingTitle.id || "new"}
          item={
            editingTitle.id
              ? data.titles.find((t) => t.id === editingTitle.id) ||
                editingTitle
              : null
          }
          wishlist={editingTitle.wishlist}
          data={data}
          mutate={mutate}
          busy={busy}
          close={() => setEditingTitle(null)}
          saved={(item) => {
            setEditingTitle(null);
            navigate(`/title/${item.id}`);
          }}
        />
      )}
      {editingCollection && data && (
        <EditCollection
          key={editingCollection.id || "new"}
          collection={editingCollection.id ? editingCollection : null}
          data={data}
          mutate={mutate}
          busy={busy}
          close={() => setEditingCollection(null)}
          saved={(c) => {
            setEditingCollection(null);
            navigate(`/collection/${c.id}`);
          }}
        />
      )}
      {help && <LibraryHelp close={() => setHelp(false)} />}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
